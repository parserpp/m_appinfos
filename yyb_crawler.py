#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
应用宝应用信息爬虫
只使用requests库，支持去重和CSV存储
"""

import requests
import json
import csv
import os
import time
import hashlib
from typing import List, Dict, Set
from datetime import datetime


class YYBCrawler:
    """应用宝爬虫类"""

    def __init__(self, csv_file: str = "yyb_apps.csv"):
        """
        初始化爬虫

        Args:
            csv_file: CSV文件路径
        """
        self.csv_file = csv_file
        self.base_url = "https://yybadaccess.3g.qq.com/v2/dc_pcyyb_official"
        self.headers = {
            "accept": "*/*",
            "accept-language": "en-US,en;q=0.9,zh-CN;q=0.8,zh;q=0.7",
            "content-type": "text/plain;charset=UTF-8",
            "dnt": "1",
            "origin": "https://sj.qq.com",
            "priority": "u=1, i",
            "referer": "https://sj.qq.com/",
            "sec-ch-ua": '"Google Chrome";v="143", "Chromium";v="143", "Not A(Brand";v="24"',
            "sec-ch-ua-mobile": "?0",
            "sec-ch-ua-platform": '"macOS"',
            "sec-fetch-dest": "empty",
            "sec-fetch-mode": "cors",
            "sec-fetch-site": "same-site",
            "user-agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/143.0.0.0 Safari/537.36"
        }

        # 去重集合，存储pkg_name
        self.existing_pkg_names: Set[str] = set()

        # 需要爬取的字段
        self.required_fields = [
            "pkg_name", "app_id", "name", "icon", "md_5",
            "apk_size", "developer", "update_time",
            "privacy_agreement", "version_name", "operator"
        ]

        # 加载已存在的数据
        self.load_existing_data()

    def load_existing_data(self):
        """从CSV文件加载已存在的pkg_name"""
        if not os.path.exists(self.csv_file):
            print(f"CSV文件不存在，将创建新文件: {self.csv_file}")
            return

        try:
            with open(self.csv_file, 'r', encoding='utf-8') as f:
                reader = csv.DictReader(f)
                for row in reader:
                    if 'pkg_name' in row:
                        self.existing_pkg_names.add(row['pkg_name'])
            print(f"已加载 {len(self.existing_pkg_names)} 个已存在的包名")
        except Exception as e:
            print(f"加载CSV文件失败: {e}")

    def save_to_csv(self, apps_data: List[Dict]):
        """保存应用数据到CSV文件"""
        if not apps_data:
            return

        file_exists = os.path.exists(self.csv_file)

        with open(self.csv_file, 'a', newline='', encoding='utf-8') as f:
            writer = csv.DictWriter(f, fieldnames=self.required_fields)

            if not file_exists:
                writer.writeheader()

            writer.writerows(apps_data)

    def build_request_body(self, offset: int, size: int = 24) -> str:
        """构建请求体"""
        body = {
            "head": {
                "cmd": "dc_pcyyb_official",
                "authInfo": {"businessId": "AuthName"},
                "deviceInfo": {"platformType": 1},
                "userInfo": {"guid": "ff92f183-0834-4fb6-bbda-0790b3543778"},
                "expSceneIds": "",
                "hostAppInfo": {"scene": "app_center"}
            },
            "body": {
                "bid": "yybhome",
                "offset": 0,
                "size": 10,
                "preview": False,
                "listS": {
                    "region": {"repStr": ["CN"]},
                    "cate_alias": {"repStr": ["all"]}
                },
                "listI": {
                    "limit": {"repInt": [size]},
                    "offset": {"repInt": [offset]}
                },
                "layout": "YYB_HOME_APP_LIBRARY_LIST"
            }
        }
        return json.dumps(body, ensure_ascii=False)

    def fetch_page(self, offset: int, retry_count: int = 3) -> List[Dict]:
        """
        获取单页数据

        Args:
            offset: 偏移量
            retry_count: 重试次数

        Returns:
            应用列表
        """
        for attempt in range(retry_count):
            try:
                data = self.build_request_body(offset)

                response = requests.post(
                    self.base_url,
                    headers=self.headers,
                    data=data.encode('utf-8'),
                    timeout=10
                )

                if response.status_code != 200:
                    print(f"请求失败: HTTP {response.status_code}")
                    continue

                result = response.json()

                if result.get("ret") != 0:
                    print(f"API返回错误: {result.get('msg', 'Unknown error')}")
                    return []

                # 提取应用列表
                components = result.get("data", {}).get("components", [])
                for component in components:
                    if component.get("cardId") == "YYB_HOME_APP_LIBRARY_LIST":
                        item_data = component.get("data", {}).get("itemData", [])
                        return item_data

                return []

            except Exception as e:
                print(f"请求异常 (尝试 {attempt + 1}/{retry_count}): {e}")
                if attempt < retry_count - 1:
                    time.sleep(2)
                else:
                    return []

        return []

    def process_app_data(self, raw_data: Dict) -> Dict:
        """
        处理原始应用数据，提取所需字段

        Args:
            raw_data: 原始应用数据

        Returns:
            处理后的应用数据
        """
        processed = {}

        for field in self.required_fields:
            value = raw_data.get(field, "")

            # 特殊处理
            if field == "update_time" and value:
                try:
                    # 转换时间戳为可读格式
                    timestamp = int(value)
                    processed[field] = datetime.fromtimestamp(timestamp).strftime("%Y-%m-%d %H:%M:%S")
                except:
                    processed[field] = value
            else:
                processed[field] = value

        return processed

    def crawl(self, start_offset: int = 4, max_pages: int = 100, delay: float = 1.0):
        """
        爬取应用信息

        Args:
            start_offset: 起始偏移量（根据文档从4开始）
            max_pages: 最大爬取页数
            delay: 请求间隔（秒）
        """
        print(f"开始爬取应用信息，从偏移量 {start_offset} 开始")
        print(f"CSV文件: {self.csv_file}")
        print(f"已存在 {len(self.existing_pkg_names)} 个应用")
        print("-" * 60)

        total_new = 0
        total_fetched = 0

        for page in range(max_pages):
            offset = start_offset + page
            print(f"正在爬取第 {page + 1} 页 (offset={offset})...")

            # 获取数据
            raw_apps = self.fetch_page(offset)

            if not raw_apps:
                print(f"第 {page + 1} 页无数据，停止爬取")
                break

            new_apps = []
            current_page_new = 0

            for raw_app in raw_apps:
                pkg_name = raw_app.get("pkg_name", "")

                # 去重检查
                if pkg_name and pkg_name not in self.existing_pkg_names:
                    processed = self.process_app_data(raw_app)
                    new_apps.append(processed)
                    self.existing_pkg_names.add(pkg_name)
                    current_page_new += 1
                else:
                    print(f"  跳过重复应用: {pkg_name}")

            # 保存新数据
            if new_apps:
                self.save_to_csv(new_apps)
                total_new += len(new_apps)
                print(f"  本页获取 {len(raw_apps)} 个应用，新增 {current_page_new} 个，已保存到CSV")
            else:
                print(f"  本页无新应用")

            total_fetched += len(raw_apps)

            # 检查是否应该停止（连续多页无新数据）
            if current_page_new == 0 and page > 10:
                print("连续多页无新数据，停止爬取")
                break

            # 延迟
            if delay > 0:
                time.sleep(delay)

        print("-" * 60)
        print(f"爬取完成!")
        print(f"总共获取 {total_fetched} 个应用")
        print(f"新增 {total_new} 个应用")
        print(f"总去重后数量: {len(self.existing_pkg_names)}")
        print(f"数据已保存到: {self.csv_file}")


def main():
    """主函数"""
    crawler = YYBCrawler(csv_file="yyb_apps.csv")

    # 爬取参数
    start_offset = 4    # 从文档中看到的起始偏移量
    max_pages = 200     # 最大页数，可调整
    delay = 1.0         # 请求间隔，避免过快

    print("应用宝应用信息爬虫")
    print("=" * 60)

    try:
        crawler.crawl(start_offset=start_offset, max_pages=max_pages, delay=delay)
    except KeyboardInterrupt:
        print("\n用户中断，已保存数据")
    except Exception as e:
        print(f"发生错误: {e}")


if __name__ == "__main__":
    main()