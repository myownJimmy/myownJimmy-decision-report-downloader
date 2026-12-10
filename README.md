# 决策系统报表下载与交付（decision-report-downloader）

> 一句话：在对话里说"下载决策系统的 XX 报表"， skill 自动登录数据决策系统、按 `导出 → Excel → 原样导出` 下载报表、上传企业微信微盘、记录保存地址，下载保存完成即结束（默认不再发企业微信提醒消息）。首次使用会询问账号密码并让你指定要下载的报表，支持一次下载多份。

**第一次用？先看 [USAGE.md](USAGE.md)** —— 面向使用者的保姆级指南：安装、首次配置、日常怎么说、出问题怎么排查。本文件偏项目说明，USAGE.md 偏手把手教学。

| 元信息 | 值 |
|---|---|
| 技能标识 | `decision-report-downloader` |
| 版本 | 1.1.3 |
| 作者 | WorkBuddy User |
| 许可证 | MIT |
| 仓库 | `https://github.com/myownJimmy/myownJimmy-decision-report-downloader.git` |
| 运行环境 | macOS / Linux · Python 3.9+ |

## 功能特性

- 登录 FineReport 数据决策系统，自动判断登录态（已登录则跳过）。
- 按目录路径定位报表，支持一次下载**多份**报表（路径用 `/` 或 `-` 分隔均可）。
- 固定走 `导出 → Excel → 原样导出`，避免误用分页导出。
- 上传企业微信微盘指定文件夹（不存在则自动创建），并把本地路径与微盘路径写入台账。下载并保存完成即结束，**默认不发企业微信提醒消息**（需要时用 `config_manager.py set notify_wecom true` 开启）。
- 下载文件名默认追加下载时刻时间戳（`YYYYMMDD_HHMMSS`），多次下载不互相覆盖，可用 `config_manager.py set download.timestamp false` 关闭。
- 账号密码、报表清单、日期范围、微盘位置均为可配置；凭据存放在 skill 目录之外，不随包分发。

## 安装

**方式 A：从源码克隆（推荐）**

```bash
git clone https://github.com/myownJimmy/myownJimmy-decision-report-downloader.git ~/.workbuddy/skills/decision-report-downloader
```

重启 / 刷新 WorkBuddy 客户端即可被发现。

**方式 B：从 Release 下载 zip**

在仓库 Releases 页下载对应版本的 zip，解压到技能目录：

```bash
unzip decision-report-downloader-v1.1.3.zip -d ~/.workbuddy/skills/
```

zip 首层目录名即技能标识 `decision-report-downloader`，放进去即可识别。

## 前置依赖

| 依赖 | 说明 |
|---|---|
| Python 3.9+ | 运行 `scripts/` 下的脚本，仅用标准库，`pip install` 无需执行 |
| bsk CLI | 由 WorkBuddy 的 `browser-skill` 技能提供，需在 PATH 中可用 |
| wecom-cli | 由 WorkBuddy 的 `wecom-unified` 插件提供，用于微盘上传 |
| 企业微信消息 Agent（大圆） | 由 WorkBuddy 运行环境提供，通过 A2A 发送提醒 |

## 配置

首次使用在对话里按引导填写即可，脚本会写入 `~/.workbuddy/decision-report-downloader/config.json`（权限 600，不进仓库）。配置优先级：**命令行参数 > 配置文件 > 默认值**。

- 账号密码：首次询问后保存，后续复用；用 `config_manager.py set account/password` 更新。
- 报表清单：`config_manager.py report add/remove/list` 管理。
- 报表路径格式：`2026年数字指标/品牌数据指标/品牌销售出货总表`（参考示例 `2026年数字指标-品牌数据指标-品牌销售出货总表` 亦可）。
- 日期范围：`config_manager.py set date.mode system_default|custom|ask_each_run`。
- 文件名时间戳：默认 `download.timestamp=true`，文件名形如 `品牌销售出货总表_20261209_183944.xlsx`；`set download.timestamp false` 可关闭。
- 微盘：`config_manager.py set wedrive.folder "品牌数据指标"`；`wedrive.space` 留空自动检测机器人自己的共享空间。
- 提醒：默认 `notify_wecom=false`（下载保存到微盘后不发消息）；需要企业微信提醒时用 `config_manager.py set notify_wecom true` 开启。

字段模板见 `config.example.env`（仅占位符，无真实凭证）。

## 调用示例

| 你会这样说 | 会发生什么 |
|---|---|
| 「下载决策系统的品牌销售出货总表」 | 首次先问账号密码和报表，之后下载该表并上传微盘即结束（默认不发提醒） |
| 「批量下载这几份报表并传到微盘」 | 按报表清单逐份下载、批量上传，保存完成即结束 |
| 「这次只下载 XX 报表」 | 用 `--only` 单次筛选，不改配置 |
| 「以后加上 XX 报表」/「不再下载 XX」 | 用 `report add/remove` 持久修改清单 |

## 目录结构

```
decision-report-downloader/
├── SKILL.md                      # 技能定义与执行流程（入口）
├── README.md                     # 本文件（给人看的门面）
├── USAGE.md                      # 使用者指南（安装/配置/日常使用/排错）
├── LICENSE                       # MIT 许可证
├── requirements.txt              # 依赖声明（无第三方依赖）
├── config.example.env            # 配置模板（仅占位符）
├── CHANGELOG.md                  # 变更记录
├── .gitignore                    # 排除真实凭证/缓存/产物
├── references/
│   ├── decision-system.md        # 决策系统页面结构与 bsk 操作细节
│   └── wecom-delivery.md         # 微盘上传、台账、A2A 提醒细节
└── scripts/
    ├── config_manager.py         # 配置与凭据管理
    ├── bsk_util.py               # bsk 辅助（按文字定位动态 @eN）
    ├── download_report.py        # 登录 + 多报表导航/查询/导出/下载
    └── deliver_report.py         # 多文件微盘上传 + 台账 + 提醒文案
```

> 提示：本机若装了触发词重叠的其他技能，可能随机命中其一；描述里已尽量写具体以降低误触发。

## 许可证

MIT © 2026 WorkBuddy User。详见 [LICENSE](LICENSE)。
