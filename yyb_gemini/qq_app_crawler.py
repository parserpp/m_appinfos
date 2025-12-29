import requests
import json
import time
import csv
import random
import os
from datetime import datetime

class TencentAppCrawler:
    def __init__(self, csv_filename='tencent_apps.csv'):
        self.url = 'https://yybadaccess.3g.qq.com/v2/dc_pcyyb_official'
        self.csv_filename = csv_filename
        self.crawled_pkg_names = set()  # 内存中的包名集合，用于去重

        # 定义CSV文件的列名（对应你要抓取的字段）
        self.fieldnames = [
            'name', 'pkg_name', 'app_id', 'icon', 'md_5',
            'ios_url', 'apk_size', 'developer', 'update_time',
            'privacy_agreement', 'version_name', 'operator'
        ]

        # 请求头 (严格照抄抓包数据)
        self.headers = {
            'accept': '*/*',
            'accept-language': 'en-US,en;q=0.9,zh-CN;q=0.8,zh;q=0.7',
            'content-type': 'text/plain;charset=UTF-8',  # 关键：服务端要求 text/plain
            'dnt': '1',
            'origin': 'https://sj.qq.com',
            'referer': 'https://sj.qq.com/',
            'user-agent': 'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/143.0.0.0 Safari/537.36',
            'cookie': 'yyb_muid=2C4AB69E01376DCF2613A3A3006D6C80;'
        }

        # 1. 初始化：先加载已有数据
        self._load_existing_data()

        # 2. 初始化写入器：以追加模式('a')打开文件
        # newline='' 防止Windows下出现空行
        # encoding='utf-8-sig' 确保Excel打开中文不乱码
        self.csv_file = open(self.csv_filename, 'a', newline='', encoding='utf-8-sig')
        self.writer = csv.DictWriter(self.csv_file, fieldnames=self.fieldnames)

        # 3. 如果文件为空（新文件），写入表头
        if os.stat(self.csv_filename).st_size == 0:
            self.writer.writeheader()
            print(f"已创建新文件 {self.csv_filename} 并写入表头。")

    def _load_existing_data(self):
        """
        启动时读取CSV，将已有的 pkg_name 加载到内存 set 中
        """
        if not os.path.exists(self.csv_filename):
            print("本地无历史数据，将开始新的抓取。")
            return

        try:
            with open(self.csv_filename, 'r', newline='', encoding='utf-8-sig') as f:
                reader = csv.DictReader(f)
                count = 0
                for row in reader:
                    # 确保 pkg_name 存在且不为空
                    if 'pkg_name' in row and row['pkg_name']:
                        self.crawled_pkg_names.add(row['pkg_name'])
                        count += 1
            print(f"成功加载历史数据：已忽略 {count} 个重复应用。")
        except Exception as e:
            print(f"读取历史文件出错 (可能是文件格式问题): {e}")

    def generate_payload(self, page_index):
        """
        构造请求体
        page_index: 对应 listI -> offset -> repInt
        """
        payload = {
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
                    "cate_alias": {"repStr": ["all"]}  # all 代表全部应用
                },
                "listI": {
                    "limit": {"repInt": [24]},      # 每页数量
                    "offset": {"repInt": [page_index]}  # 翻页参数
                },
                "layout": "YYB_HOME_APP_LIBRARY_LIST"
            }
        }
        return json.dumps(payload)

    def parse_timestamp(self, ts):
        """时间戳转字符串"""
        try:
            if not ts: return ""
            return datetime.fromtimestamp(int(ts)).strftime('%Y-%m-%d %H:%M:%S')
        except:
            return str(ts)

    def fetch_page(self, page_index):
        """发送请求"""
        print(f"正在请求第 {page_index} 页数据...", end="")
        try:
            # 注意：headers里声明了text/plain，所以这里用 data=字符串，而不是 json=对象
            resp = requests.post(
                self.url,
                headers=self.headers,
                data=self.generate_payload(page_index),
                timeout=10
            )
            if resp.status_code == 200:
                print("成功")
                return resp.json()
            else:
                print(f"失败 (状态码: {resp.status_code})")
                return None
        except Exception as e:
            print(f"异常: {e}")
            return None

    def parse_and_save(self, json_data):
        """解析并保存数据"""
        if not json_data or 'data' not in json_data:
            return False

        components = json_data.get('data', {}).get('components', [])
        has_new_data = False

        for comp in components:
            # 找到应用列表组件
            if comp.get('cardId') == 'YYB_HOME_APP_LIBRARY_LIST':
                items = comp.get('data', {}).get('itemData', [])

                if not items:
                    return False

                for item in items:
                    pkg = item.get('pkg_name')

                    # --- 核心去重逻辑 ---
                    if not pkg or pkg in self.crawled_pkg_names:
                        continue  # 如果包名为空或已存在，跳过

                    # 提取字段
                    row = {
                        'name': item.get('name', ''),
                        'pkg_name': pkg,
                        'app_id': item.get('app_id', ''),
                        'icon': item.get('icon', ''),
                        'md_5': item.get('md_5', ''),
                        'ios_url': item.get('ios_url', ''),
                        'apk_size': item.get('apk_size', ''),
                        'developer': item.get('developer', ''),
                        'update_time': self.parse_timestamp(item.get('update_time')),
                        'privacy_agreement': item.get('privacy_agreement', ''),
                        'version_name': item.get('version_name', ''),
                        'operator': item.get('operator', '')
                    }

                    # 写入CSV
                    self.writer.writerow(row)
                    # 更新内存中的去重集合
                    self.crawled_pkg_names.add(pkg)
                    has_new_data = True

        # 刷新缓冲区，确保数据写入磁盘
        self.csv_file.flush()
        return has_new_data

    def run(self, start_page=0, max_pages=10):
        """主运行循环"""
        print(f"开始抓取，计划抓取 {max_pages} 页...")

        for i in range(start_page, start_page + max_pages):
            data = self.fetch_page(i)
            if data:
                is_saved = self.parse_and_save(data)
                if not is_saved:
                    print(f"第 {i} 页没有新数据（可能已全部抓取过或到达末尾）。")
                else:
                    print(f"第 {i} 页数据已处理。")

            # 随机延时 1-3 秒
            time.sleep(random.uniform(1, 3))

        self.csv_file.close()
        print("抓取结束，文件已关闭。")

if __name__ == "__main__":
    # 实例化并运行
    # start_page=4 是参考你的抓包文件，通常第一页可能是0或1，你可以根据需要调整
    crawler = TencentAppCrawler()
    crawler.run(start_page=2, max_pages=100)
