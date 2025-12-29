# 应用宝应用信息爬虫

基于 Python + requests 实现的应用宝应用信息爬虫，支持去重和CSV存储。

## 功能特点

✅ **纯 requests 实现** - 无需 Selenium 或其他浏览器自动化工具
✅ **智能去重** - 基于包名 (pkg_name) 自动去重
✅ **断点续爬** - 支持从上次中断位置继续爬取
✅ **数据持久化** - 自动保存到 CSV 文件
✅ **错误重试** - 自动重试失败的请求
✅ **进度显示** - 实时显示爬取进度和统计信息

## 爬取字段

### 核心字段
- `pkg_name` - 包名（唯一标识）
- `app_id` - 应用宝应用ID
- `name` - 应用名称
- `icon` - 应用图标URL
- `md_5` - APK MD5值
- `apk_size` - APK大小（字节）
- `developer` - 开发者
- `update_time` - 更新时间（已格式化）
- `privacy_agreement` - 隐私协议URL
- `version_name` - 版本号
- `operator` - 运营商

### 扩展字段（高级版）
- `download_url` - 下载链接
- `is_game` - 是否游戏
- `is_cloud_game` - 是否云游戏
- `ios_url` - iOS应用链接
- `tags` - 标签
- `average_rating` - 平均评分
- `editor_intro` - 编辑介绍
- ... 等29个字段

## 使用方法

### 1. 基础版（推荐新手）
```bash
python yyb_crawler.py
```

### 2. 高级版（功能更全）
```bash
python yyb_crawler_advanced.py
```

### 3. 测试API
```bash
python test_crawler.py
```

## 配置参数

在代码中修改以下参数：

```python
config = {
    "csv_file": "yyb_apps.csv",      # 输出文件名
    "start_offset": 4,               # 起始偏移量（从4开始）
    "max_pages": 200,                # 最大爬取页数
    "delay": 1.0                     # 请求间隔（秒）
}
```

## 文件说明

- `yyb_crawler.py` - 基础版爬虫
- `yyb_crawler_advanced.py` - 高级版爬虫（推荐）
- `test_crawler.py` - API测试脚本
- `yyb_apps.csv` - 基础版输出文件
- `yyb_apps_detailed.csv` - 高级版输出文件

## 去重机制

爬虫会自动：
1. 检查CSV文件中已存在的 `pkg_name`
2. 跳过已存在的应用
3. 只保存新应用到CSV

因此可以安全地多次运行，不会产生重复数据。

## 注意事项

1. **请求频率** - 代码已内置延迟，避免过快请求
2. **网络环境** - 确保网络连接稳定
3. **数据量** - 应用宝有大量应用，建议分批次爬取
4. **合规性** - 请遵守相关法律法规和网站条款

## 数据示例

```csv
pkg_name,app_id,name,icon,md_5,apk_size,developer,update_time,privacy_agreement,version_name,operator
com.p1.mobile.putong,10604320,探探,http://pp.myapp.com/...,5EE2A531...,145878182,探探文化发展（北京）有限公司,2025-12-28 14:42:11,https://...,7.0.4,探探文化发展（北京）有限公司
```

## 故障排除

**问题：请求失败**
- 检查网络连接
- 检查请求头是否正确
- 尝试增加延迟

**问题：无数据返回**
- 可能已爬取到末尾
- 检查偏移量设置

**问题：CSV文件乱码**
- 使用Excel打开时选择UTF-8编码
- 或使用文本编辑器查看

## 扩展建议

1. **多线程** - 可添加线程池提高速度
2. **代理支持** - 添加代理IP池
3. **数据清洗** - 进一步处理数据
4. **数据库存储** - 支持MySQL/MongoDB

---

**最后更新**: 2025-12-29
**版本**: 1.0