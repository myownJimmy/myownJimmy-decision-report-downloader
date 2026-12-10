# 变更记录

## v1.1.3

- 企业微信提醒默认关闭：`notify_wecom` 默认值由 `true` 改为 `false`，下载并保存到微盘后链路即结束，不再额外推送提醒消息，也不需要用户确认。需要提醒时用 `config_manager.py set notify_wecom true` 开启。
- 健壮性修复：单日期框报表（如"总长日报"系列）不再因缺少起止日期对而报错，改为保留系统默认日期。
- 同步更新 SKILL.md / README.md / USAGE.md / config.example.env / references/wecom-delivery.md。

## v1.1.2

- 下载文件名默认在扩展名前追加下载时刻时间戳（`YYYYMMDD_HHMMSS`，如 `品牌销售出货总表_20261209_183944.xlsx`），避免多次下载互相覆盖；`--out` 显式指定路径时不加。
- 新增配置项 `download.timestamp`（默认 `true`），可用 `config_manager.py set download.timestamp false` 关闭。
- 台账的报表名反查兼容带时间戳的文件名，记录保持干净。
- 脚本健壮性修复：新增 `bsk_util.open_url`（复用会话时规避 bsk 严格观察策略报错）、`all_refs`/`hover_label`，并让 `click_label` 对决策系统目录树的重复节点自动容错；`deliver_report` 上传前先把文件暂存到 wecom-cli 沙箱目录再上传。
- 同步更新 SKILL.md / README.md / USAGE.md / config.example.env。

## v1.1.1

- 新增 `USAGE.md` 使用者指南：安装、首次配置、日常使用话术、存放位置、配置速查、常见问题排查、凭据与安全说明。
- README 顶部加入指南入口，目录结构中登记 `USAGE.md`。
- 无功能变更。

## v1.1.0

- 报表配置由单个改为 `reports[]` 列表，支持一次下载多份报表。
- 首次使用引导用户指定报表并给出参考示例；报表路径 `/` 与 `-` 两种格式自动归一化。
- 新增 `report add/remove/list` 子命令；下载脚本支持 `--only` 单次筛选。
- 上传脚本支持多文件批量上传，提醒文案汇总全部报表。
- 迁移旧的单报表配置，向后兼容。
- 提升可移植性：移除本机绝对路径，共享空间自动检测。

## v1.0.0

- 初始版本：登录决策系统 → 查询报表 → Excel 原样导出 → 上传企业微信微盘 → 记录地址 → 企业微信提醒。
- 凭据与配置持久化在 skill 目录之外，首次确认后复用。
