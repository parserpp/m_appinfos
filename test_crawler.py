#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
测试应用宝爬虫
"""

import requests
import json
from datetime import datetime


def test_single_request():
    """测试单个请求"""
    url = "https://yybadaccess.3g.qq.com/v2/dc_pcyyb_official"

    headers = {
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

    # 测试偏移量4（文档中的第一个示例）
    data = {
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
                "limit": {"repInt": [24]},
                "offset": {"repInt": [4]}
            },
            "layout": "YYB_HOME_APP_LIBRARY_LIST"
        }
    }

    try:
        print("发送请求...")
        response = requests.post(
            url,
            headers=headers,
            data=json.dumps(data, ensure_ascii=False).encode('utf-8'),
            timeout=10
        )

        print(f"状态码: {response.status_code}")

        if response.status_code == 200:
            result = response.json()
            print(f"返回结果: {result.get('ret')} - {result.get('msg')}")

            # 提取应用列表
            components = result.get("data", {}).get("components", [])
            for component in components:
                if component.get("cardId") == "YYB_HOME_APP_LIBRARY_LIST":
                    item_data = component.get("data", {}).get("itemData", [])
                    print(f"\n获取到 {len(item_data)} 个应用:")

                    for i, app in enumerate(item_data[:3]):  # 只显示前3个
                        print(f"\n应用 {i+1}:")
                        print(f"  包名: {app.get('pkg_name')}")
                        print(f"  ID: {app.get('app_id')}")
                        print(f"  名称: {app.get('name')}")
                        print(f"  开发者: {app.get('developer')}")
                        print(f"  版本: {app.get('version_name')}")
                        print(f"  大小: {app.get('apk_size')}")
                        print(f"  更新时间: {app.get('update_time')}")

                        # 转换时间戳
                        try:
                            ts = int(app.get('update_time', '0'))
                            if ts > 0:
                                dt = datetime.fromtimestamp(ts)
                                print(f"  更新时间(格式化): {dt}")
                        except:
                            pass
        else:
            print(f"请求失败: {response.text}")

    except Exception as e:
        print(f"错误: {e}")


if __name__ == "__main__":
    print("测试应用宝爬虫API")
    print("=" * 50)
    test_single_request()