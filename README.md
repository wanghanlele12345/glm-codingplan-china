# GLM Coding Plan 自动抢购助手

智谱 GLM Coding Pro Plan 自动抢购 Python 脚本，支持绕过按钮禁用限制，自动点击订阅。

## 功能特性

- 自动注入穿透脚本，解锁被禁用的订阅按钮
- 支持选择套餐周期：连续包月 / 连续包季 / 连续包年
- 支持选择套餐类型：Lite / Pro / Max
- 自动检测并关闭"人数较多"弹窗，自动重试
- 支持测试模式（不等10点）和正式抢购模式
- 等待登录完成后按 Enter 继续

## 安装依赖

```bash
pip install playwright
playwright install chromium
```

## 使用方法

### 交互模式（推荐）

```bash
python3 auto_buy.py
```

脚本会提示：
1. 选择套餐周期（1=连续包月, 2=连续包季, 3=连续包年）
2. 选择套餐类型（lite/pro/max）
3. 打开浏览器等待登录
4. 登录后按 Enter 或等待自动检测

### 命令行参数模式

```bash
# 测试模式 - Pro 连续包月
python3 auto_buy.py --test

# 正式模式 - Pro 连续包年
python3 auto_buy.py --period 3 --plan max

# 完整参数
python3 auto_buy.py --test --period 2 --plan pro
```

### 参数说明

| 参数 | 说明 | 默认值 |
|------|------|--------|
| `--test, -t` | 测试模式，不等待10点 | False |
| `--period, -p` | 套餐周期 (1/2/3) | 1 |
| `--plan` | 套餐类型 (lite/pro/max) | pro |

## 套餐周期选项

- `1` - 连续包月
- `2` - 连续包季（9折）
- `3` - 连续包年（8折）

## 套餐类型选项

- `lite` - Lite（￥44.1/月）
- `pro` - Pro（￥134.1/月，最受欢迎）
- `max` - Max（￥422.1/月）

## 工作原理

1. **穿透脚本注入**：在页面加载前拦截 `JSON.parse` 和 `fetch`，将 `isSoldOut`、`disabled` 等字段强制改为可用状态
2. **自动点击**：检测到按钮可点击后自动点击"特惠订阅"
3. **弹窗处理**：检测到"人数较多"弹窗后自动关闭并重试
4. **持续监控**：每2秒检查一次按钮状态，确保第一时间抢购

## 注意事项

- 请在10点前运行脚本并保持页面打开
- 不要刷新页面，以免失去排队位置
- 脚本会持续运行直到抢到或用户手动中断
- 仅供学习研究使用，请遵守网站服务条款

## 项目结构

```
.
├── auto_buy.py          # 主脚本
├── README.md            # 说明文档
└── 智谱 GLM Coding 特惠订购抢购助手-6.5.0.user.js  # Tampermonkey版本参考
```

## License

MIT License
