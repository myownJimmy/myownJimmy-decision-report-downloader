---
name: decision-report-downloader
display_name: 决策系统报表下载与交付
display_name_en: Decision Report Downloader
description: 登录 FineReport 数据决策系统下载指定报表，按"导出-Excel-原样导出"导出，保存到企业微信微盘。当用户要求"下载决策系统报表""导出品牌销售出货总表""批量下载报表"时使用。首次确认账号密码并让用户指定报表，支持多报表。
description_zh: 从数据决策系统批量下载报表，导出 Excel 后上传微盘保存。
description_en: Batch-download reports from a FineReport decision system, export to Excel and save to WeDrive.
examples_zh:
- "下载决策系统的品牌销售出货总表"
- "批量下载这几份报表并传到微盘"
- "导出 2026年数字指标的报表，提醒我"
version: 1.1.3
author: WorkBuddy User
agent_created: true
---

# 决策系统报表下载与交付

## 用途

把"登录决策系统 → 查询报表 → Excel 原样导出 → 上传微盘 → 记录地址"这条链路固化为可重复执行的流程。下载并保存到微盘后即结束，**默认不再发送企业微信提醒消息**（如需要可用 `config_manager.py set notify_wecom true` 开启）。凭据与配置持久化在 skill 目录之外，首次需确认账号密码并让用户指定要下载的报表，之后自动复用。**支持一次下载多个报表**：报表以列表形式配置，脚本逐份打开、查询、导出、上传。

## 前置依赖

- **浏览器自动化**：`bsk` CLI（browser-skill 技能提供），需在 PATH 中可用。脚本直接调用 `bsk`，不依赖固定工作目录。
- **企业微信微盘**：`wecom-cli`（由 wecom-unified 插件提供，通常已在 PATH）。上传为非消息类操作，走 CLI。
- **企业微信提醒（默认关闭）**：默认不发送。仅当 `notify_wecom=true` 时，才通过 A2A 消息 Agent（大圆）发送给当前用户；脚本只生成提醒文案，实际发送由 agent 完成。
- **Python 3**：调用所有 `scripts/*.py`。

## 配置与凭据（重要）

配置文件路径：`~/.workbuddy/decision-report-downloader/config.json`（权限 600）。**存放在 skill 目录之外**，打包/分发 skill 不会泄露凭据。字段包括 account / password / report_url / **reports[]**（报表列表）/ date{mode,start,end} / download{dir,timestamp} / wedrive{space,folder,upload} / notify_wecom / ledger。其中 `download.timestamp`（默认 `true`）控制下载文件名是否追加下载时刻时间戳；`notify_wecom`（默认 `false`）控制在保存到微盘后是否额外推送一条企业微信提醒消息，默认不推送。

**报表路径格式**：用 `/` 分隔层级，最后一段为报表名，前面为逐级目录，例如 `2026年数字指标/品牌数据指标/品牌销售出货总表`。用户若用 `-` 格式（参考示例 `2026年数字指标-品牌数据指标-品牌销售出货总表`），脚本会自动归一化。每个报表存为 `{path, groups[], name, filename}`，`filename` 默认 `<报表名>.xlsx`。

`date.mode` 三种取值：
- `system_default`：沿用系统预填范围（当月 1 日至今），不改动日期框。
- `custom`：使用 `date.start` / `date.end`（`YYYY-MM-DD`）。
- `ask_each_run`：每次运行先向用户询问起止日期，再用 `set` 临时写入 `custom` 后导出。

`wedrive.space` 留空时，脚本会自动检测机器人自己的共享空间（名字以"的共享空间"结尾且唯一命中）；多命中或未命中会提示通过 `set wedrive.space` 明确指定。

### 首次使用：确认账号密码 + 指定报表

1. 检查配置是否就绪：
   `python3 <skill>/scripts/config_manager.py exists` —— 退出码 0 表示已配置（账号、密码、至少 1 个报表齐全）。
2. **若未配置，必须向用户收集两类信息**（用自然语言提问，不要用多选）：
   - **账号与密码**。
   - **要下载的报表**：给出参考示例并要求用户按同样格式提供，可多份。话术示例：
     > "首次使用请提供：① 决策系统账号和密码；② 要下载的报表路径（可多份，每行一个）。格式参考：`2026年数字指标-品牌数据指标-品牌销售出货总表`。"
     用户给出的 `-` 格式脚本会自动归一化。若用户只说"用参考的"，则用该示例报表。
3. 初始化（ `--report` 可重复传入多份）：
   ```bash
   python3 <skill>/scripts/config_manager.py init \
     --account "<用户账号>" --password "<用户密码>" \
     --report "2026年数字指标-品牌数据指标-品牌销售出货总表" \
     [--report "另一个报表路径"] \
     [--date-mode custom --date-start YYYY-MM-DD --date-end YYYY-MM-DD] \
     [--wedrive-space "<机器人自己的共享空间名>" --wedrive-folder "品牌数据指标"] \
     [--no-wedrive-upload] [--no-notify]
   ```
4. 查看当前配置（密码脱敏）：`config_manager.py show`；读取单项：`config_manager.py get date.mode`；修改：`config_manager.py set date.mode custom`。

### 管理报表列表

- 列出：`config_manager.py report list`
- 增：`config_manager.py report add "<路径>" [--filename "自定义.xlsx"]`
- 删：`config_manager.py report remove "<路径或报表名>"`
- 用户说"这次只下载 XX 报表"时，用 `download_report.py --only "<路径或名称>"` 单次筛选，不改配置。
- 用户说"以后也下载/不再下载 XX"时，用 `report add/remove` 持久修改。

## 工作流

按顺序执行以下步骤。遇到登录验证码/二次确认等无法自动处理的页面，用浏览器工具的 `request-help`（或截图 + 自然语言）请用户介入，不要盲目重试。

### 步骤 1：下载报表（支持多份）

```bash
# 下载配置中的全部报表
python3 <skill>/scripts/download_report.py
# 只下载某一份（单次）
python3 <skill>/scripts/download_report.py --only "<路径或报表名>"
# 单报表时覆盖输出路径（多报表请勿用 --out）
python3 <skill>/scripts/download_report.py --only "<名称>" --out "/some/path/x.xlsx"
```

脚本会自动：打开决策系统 → 判断登录态 → **按报表列表逐份**展开各级目录、打开报表、点"查询"等待数据加载、导出 `Excel > 原样导出` → 保存到本地。日期范围只填一次（切换报表页签时通常保留）。**下载文件名默认在扩展名前追加下载时刻时间戳**（`YYYYMMDD_HHMMSS`，例如 `品牌销售出货总表_20261209_183944.xlsx`），避免多次下载互相覆盖；用 `--out` 显式指定路径时不加时间戳。可用 `config_manager.py set download.timestamp false` 关闭。每份成功输出一行 `OK: <路径> (<字节数> bytes)`，末尾输出：

- `DOWNLOADED_COUNT=<n>`：本次下载份数。
- `DOWNLOADED_PATHS=<json数组>`：所有本地路径，步骤 2 直接拿这个数组。

- 若 `date.mode=ask_each_run`：运行前先向用户询问起止日期，然后 `config_manager.py set date.start ...` / `set date.end ...` / `set date.mode custom`，之后调用本脚本；导出后如需恢复可再 `set date.mode ask_each_run`。
- 若脚本报"login form not recognized / login did not succeed"：手动用 bsk 打开页面观察登录表单，修正 `download_report.py` 中登录输入框的定位后重试；或请用户手动登录，登录态会保留在会话中。
- 若报"原样导出 menu item not found"：先用 bsk 手动点开 `导出 > Excel` 子菜单，确认菜单文案，再调整脚本中的 label。
- 若某份报表路径展开失败：用 `config_manager.py report list` 核对路径层级是否与决策系统目录树一致，必要时用 `report add` 重新添加。

### 步骤 2：上传微盘并记录地址（多文件）

把步骤 1 的 `DOWNLOADED_PATHS` 数组展开为多个参数：

```bash
python3 <skill>/scripts/deliver_report.py "<路径1>" "<路径2>" "<路径3>"
```

脚本会自动：定位共享空间与"品牌数据指标"文件夹（不存在则创建）→ 逐份上传 → 每份追加一条记录到台账（`~/.workbuddy/decision-report-downloader/download_ledger.jsonl`，含时间、报表路径、日期范围、本地路径、微盘路径）→ 输出两行关键结果：

- `SAVED_ADDRESSES=<json数组>`：各文件的本地路径与微盘路径。
- `REMINDER=...`：汇总了全部报表的企业微信提醒文案。

若 `wedrive.upload=false`，跳过上传，仅记录本地路径。

### 步骤 3：企业微信推送提醒（默认跳过）

**默认不执行**：`notify_wecom` 默认为 `false`，下载并保存到微盘后链路即结束，不再推送企业微信提醒消息。仅在对话中报告下载与保存结果即可，不要额外发消息、也不要向用户确认。

仅当用户显式开启 `notify_wecom=true` 时才执行本步骤：取步骤 2 输出的 `REMINDER=` 文案，通过 A2A 消息 Agent（大圆）发送给当前用户：

```
A2ASendMessage(agent_id=<运行时企业微信消息 Agent 的 id>,
  message="请给当前用户发送一条提醒消息，内容为：<REMINDER文案>")
```

发送后确认返回结果（是否成功）。

### 步骤 4：收尾

记忆一条工作日志到当前项目 `YYYY-MM-DD.md`，包含报表清单、日期范围、本地路径、微盘路径；仅在确实发送了提醒时记录提醒是否成功。

## 关键约束

- **首次必须指定报表**：未配置报表时，`exists` 返回失败；务必让用户提供参考格式的报表路径后再 init，不要用空列表初始化。
- **报表路径**：`/` 或 `-` 分隔均可，最后一段必须是报表名；层级要与决策系统目录树一致。用 `report list` 随时核对。
- **多报表**：下载脚本按列表顺序逐份处理并汇总 `DOWNLOADED_PATHS`；上传脚本接受多个路径；提醒文案自动汇总全部报表。`--out` 仅单报表可用。
- **凭据**：只在 `config_manager.py init/set` 时写入；任何回复中不得回显明文密码；`show` 默认脱敏。
- **ID 不外露**：微盘的 space_id / folder_id / file_id 等仅内部流转，回复中用可读名称（空间名、文件夹名、路径）。
- **导出方式固定**：必须走 `导出 > Excel > 原样导出`，不要用"分页导出"或"分页分Sheet导出"。
- **文件名时间戳**：默认给下载文件名追加 `YYYYMMDD_HHMMSS` 时间戳以区分每次下载；上传微盘与台账均沿用该文件名。需要固定文件名时 `set download.timestamp false`。
- **不主动发企业微信消息**：默认 `notify_wecom=false`，下载并保存微盘后链路即结束；不要在企业微信推送提醒，也不要发消息向用户确认。只有用户明确要求提醒且已 `set notify_wecom true` 时才走步骤 3。
- **登录态**：bsk 会话可能保留上次登录，脚本会先判断；不要重复登录导致会话异常。
- **不要盲目重试**：bsk 出现 `dialog_pending` / `effect_state=unknown` / 框架变化时，先 `sync` 并观察实际状态再决定下一步。

## 参考文档

- @references/decision-system.md：决策系统页面结构、bsk 动态引用定位方法、登录/导出/日期框细节与排错。
- @references/wecom-delivery.md：微盘文件夹查找/创建、上传、台账格式、A2A 提醒发送细节。

## 资源

- `scripts/config_manager.py`：配置与凭据管理（init / show / get / set / exists / reset / path / **report add|remove|list**）。时间戳开关：`set download.timestamp false`。
- `scripts/bsk_util.py`：bsk 辅助函数（按文字定位 @eN、观察、点击、等待）。
- `scripts/download_report.py`：登录 + 按报表列表逐份导航/查询/导出/下载（支持 `--only`）。
- `scripts/deliver_report.py`：多文件微盘上传 + 台账记录 + 提醒文案生成。
