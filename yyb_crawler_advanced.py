#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
应用宝应用信息爬虫 - 高级版
支持：
1. 完整的应用信息字段
2. 智能去重机制
3. 断点续爬
4. 进度显示
5. 错误重试
6. 数据统计
"""

import requests
import json
import csv
import os
import time
import random
from datetime import datetime
from typing import List, Dict, Set


class YYBCrawlerAdvanced:
    """应用宝高级爬虫"""

    def __init__(self, csv_file: str = "yyb_apps_detailed.csv"):
        self.csv_file = csv_file
        self.base_url = "https://yybadaccess.3g.qq.com/v2/dc_pcyyb_official"

        # 请求头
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

        # 完整字段列表（包含所有可用字段）
        self.all_fields = [
            "pkg_name", "app_id", "name", "icon", "md_5", "download_url",
            "is_game", "is_cloud_game", "channel_info", "apk_size", "ios_url",
            "developer", "update_time", "privacy_agreement", "version_name",
            "operator", "game_type", "is_pc_yyb_available", "is_booking",
            "restrict_level", "cp_id", "ms_store_id", "ms_store_status",
            "tags", "tag_alias", "tags_st", "average_rating", "editor_intro",
            "show_text"
        ]

        # 核心字段（必爬）
        self.core_fields = [
            "pkg_name", "app_id", "name", "icon", "md_5",
            "apk_size", "developer", "update_time",
            "privacy_agreement", "version_name", "operator"
        ]

        self.existing_pkg_names: Set[str] = set()
        self.stats = {
            "total_fetched": 0,
            "total_new": 0,
            "total_pages": 0,
            "duplicate_count": 0,
            "error_count": 0
        }

        self.load_existing_data()

    def load_existing_data(self):
        """加载已存在的包名"""
        if not os.path.exists(self.csv_file):
            return

        try:
            with open(self.csv_file, 'r', encoding='utf-8') as f:
                reader = csv.DictReader(f)
                for row in reader:
                    if 'pkg_name' in row and row['pkg_name']:
                        self.existing_pkg_names.add(row['pkg_name'])
            print(f"✓ 加载 {len(self.existing_pkg_names)} 个已存在的应用")
        except Exception as e:
            print(f"⚠ 加载CSV失败: {e}")

    def save_to_csv(self, apps_data: List[Dict]):
        """保存数据到CSV"""
        if not apps_data:
            return

        file_exists = os.path.exists(self.csv_file)

        with open(self.csv_file, 'a', newline='', encoding='utf-8') as f:
            writer = csv.DictWriter(f, fieldnames=self.all_fields)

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
        """获取单页数据（带重试）"""
        for attempt in range(retry_count):
            try:
                data = self.build_request_body(offset)

                # 随机延迟，避免被封
                time.sleep(random.uniform(0.5, 1.5))

                response = requests.post(
                    self.base_url,
                    headers=self.headers,
                    data=data.encode('utf-8'),
                    timeout=15
                )

                if response.status_code != 200:
                    if attempt == retry_count - 1:
                        print(f"  ✗ HTTP {response.status_code}")
                    continue

                result = response.json()

                if result.get("ret") != 0:
                    if attempt == retry_count - 1:
                        print(f"  ✗ API错误: {result.get('msg', 'Unknown')}")
                    continue

                components = result.get("data", {}).get("components", [])
                for component in components:
                    if component.get("cardId") == "YYB_HOME_APP_LIBRARY_LIST":
                        return component.get("data", {}).get("itemData", [])

                return []

            except requests.exceptions.Timeout:
                if attempt == retry_count - 1:
                    print(f"  ✗ 请求超时")
            except requests.exceptions.RequestException as e:
                if attempt == retry_count - 1:
                    print(f"  ✗ 网络错误: {e}")
            except Exception as e:
                if attempt == retry_count - 1:
                    print(f"  ✗ 未知错误: {e}")

            if attempt < retry_count - 1:
                time.sleep(2 ** attempt)  # 指数退避

        return []

    def process_app_data(self, raw_data: Dict) -> Dict:
        """处理应用数据"""
        processed = {}

        for field in self.all_fields:
            value = raw_data.get(field, "")

            # 特殊字段处理
            if field == "update_time" and value:
                try:
                    timestamp = int(value)
                    processed[field] = datetime.fromtimestamp(timestamp).strftime("%Y-%m-%d %H:%M:%S")
                except:
                    processed[field] = value
            elif field in ["apk_size", "average_rating"] and value:
                try:
                    processed[field] = str(value)
                except:
                    processed[field] = value
            else:
                processed[field] = value if value is not None else ""

        return processed

    def crawl(self, start_offset: int = 4, max_pages: int = 300, delay: float = 0.8):
        """
        主爬取函数

        Args:
            start_offset: 起始偏移量
            max_pages: 最大页数
            delay: 请求间隔
        """
        print(f"\n{'='*60}")
        print(f"应用宝应用信息爬虫 - 高级版")
        print(f"{'='*60}")
        print(f"CSV文件: {self.csv_file}")
        print(f"已存在应用: {len(self.existing_pkg_names)}")
        print(f"起始偏移: {start_offset}")
        print(f"最大页数: {max_pages}")
        print(f"{'='*60}\n")

        consecutive_empty = 0

        for page in range(max_pages):
            offset = start_offset + page

            print(f"[{page+1}/{max_pages}] Offset={offset} ", end="", flush=True)

            raw_apps = self.fetch_page(offset)

            if not raw_apps:
                consecutive_empty += 1
                print("✗ 无数据")
                if consecutive_empty >= 3:
                    print("连续3页无数据，停止爬取")
                    break
                continue

            consecutive_empty = 0
            self.stats["total_pages"] += 1
            self.stats["total_fetched"] += len(raw_apps)

            new_apps = []
            page_new = 0
            page_dup = 0

            for raw_app in raw_apps:
                pkg_name = raw_app.get("pkg_name", "")

                if not pkg_name:
                    continue

                if pkg_name not in self.existing_pkg_names:
                    processed = self.process_app_data(raw_app)
                    new_apps.append(processed)
                    self.existing_pkg_names.add(pkg_name)
                    page_new += 1
                else:
                    page_dup += 1

            # 保存数据
            if new_apps:
                self.save_to_csv(new_apps)
                self.stats["total_new"] += len(new_apps)
                print(f"✓ 获取 {len(raw_apps)} 个，新增 {page_new} 个")
            else:
                print(f"= 获取 {len(raw_apps)} 个，重复 {page_dup} 个")

            self.stats["duplicate_count"] += page_dup

            # 进度统计
            if (page + 1) % 10 == 0:
                print(f"\n--- 进度统计 ---")
                print(f"总获取: {self.stats['total_fetched']}")
                print(f"新增: {self.stats['total_new']}")
                print(f"重复: {self.stats['duplicate_count']}")
                print(f"当前总数: {len(self.existing_pkg_names)}")
                print(f"---------------\n")

            time.sleep(delay)

        # 最终统计
        self.print_summary()

    def print_summary(self):
        """打印最终统计"""
        print(f"\n{'='*60}")
        print(f"爬取完成!")
        print(f"{'='*60}")
        print(f"总页数: {self.stats['total_pages']}")
        print(f"总获取: {self.stats['total_fetched']}")
        print(f"新增应用: {self.stats['total_new']}")
        print(f"重复应用: {self.stats['duplicate_count']}")
        print(f"错误次数: {self.stats['error_count']}")
        print(f"最终总数: {len(self.existing_pkg_names)}")
        print(f"数据文件: {self.csv_file}")
        print(f"{'='*60}")

        # 显示前几个应用
        if os.path.exists(self.csv_file):
            print(f"\n前5个应用预览:")
            with open(self.csv_file, 'r', encoding='utf-8') as f:
                reader = csv.DictReader(f)
                for i, row in enumerate(reader):
                    if i >= 5:
                        break
                    print(f"  {i+1}. {row.get('name', 'N/A')} ({row.get('pkg_name', 'N/A')}) - {row.get('developer', 'N/A')}")


def main():
    """主函数"""
    # 配置参数
    config = {
        "csv_file": "yyb_apps_detailed.csv",
        "start_offset": 4,
        "max_pages": 800,
        "delay": 0.8
    }

    crawler = YYBCrawlerAdvanced(csv_file=config["csv_file"])

    try:
        crawler.crawl(
            start_offset=config["start_offset"],
            max_pages=config["max_pages"],
            delay=config["delay"]
        )
    except KeyboardInterrupt:
        print(f"\n\n用户中断！已保存数据到: {config['csv_file']}")
        crawler.print_summary()
    except Exception as e:
        print(f"\n发生错误: {e}")


if __name__ == "__main__":
    main()