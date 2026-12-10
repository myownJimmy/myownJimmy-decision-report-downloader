# 使用指南 · 决策系统报表下载与交付

> 给第一次用这个技能的同事。照着走一遍，大约 5 分钟，之后每次只需要说一句话。

**这个技能解决什么问题**：以前下载一份报表，要打开决策系统、输账号密码、点进三层目录、找到报表、等数据加载、点导出、选 Excel、选"原样导出"、再把文件传到微盘。现在这些动作全部交给它，你只需要说一句"下载决策系统的 XX 报表"，下载并保存到微盘就结束了（默认不会额外发企业微信提醒消息）。

---

## 目录

1. [三步开始](#一三步开始)
2. [安装](#二安装)
3. [首次配置](#三首次配置只会发生一次)
4. [日常使用](#四日常使用怎么说)
5. [东西都存哪了](#五下载完东西都存哪了)
6. [改配置速查](#六改配置速查常见场景)
7. [出问题怎么办](#七出问题怎么办)
8. [凭据与安全](#八凭据与安全)
9. [卸载与重置](#九卸载与重置)

---

## 一、三步开始

| 步骤 | 你要做的 | 大概耗时 |
|---|---|---|
| 1. 安装 | 把技能目录放到 `~/.workbuddy/skills/` 下 | 1 分钟 |
| 2. 首次配置 | 回答它两个问题：账号密码 + 要下载哪些报表 | 2 分钟 |
| 3. 开始用 | 说一句"下载决策系统的 XX 报表" | 每次 0 分钟 |

装好第一次跑之后，账号密码和报表清单会被记住，**以后不用再填**。

---

## 二、安装

### 先确认前置条件

这个技能不是独立程序，它靠三个东西干活。装之前确认一下：

| 依赖 | 怎么确认 | 没有怎么办 |
|---|---|---|
| WorkBuddy 客户端 | 你正在用 | — |
| `bsk` 命令（浏览器自动化） | 终端执行 `which bsk`，有输出即可 | 装 WorkBuddy 的 `browser-skill` 技能 |
| `wecom-cli` 命令（企业微信微盘） | 终端执行 `which wecom-cli`，有输出即可 | 装 WorkBuddy 的 `wecom-unified` 插件 |
| 企业微信消息 Agent | 仅当开启"提醒"功能时才需要；默认不发消息，可忽略此项 | 检查企业微信连接状态 |

Python 3.9 以上即可，**不需要 `pip install` 任何东西**（脚本只用标准库）。

### 方式 A：下载 zip（推荐，最简单）

1. 打开仓库的 Releases 页面：<https://github.com/myownJimmy/myownJimmy-decision-report-downloader/releases>
2. 下载 `decision-report-downloader-v1.1.3.zip`
3. 解压到技能目录：

```bash
unzip decision-report-downloader-v1.1.3.zip -d ~/.workbuddy/skills/
```

zip 里的首层目录名就是技能标识 `decision-report-downloader`，解压完路径应该是：

```
~/.workbuddy/skills/decision-report-downloader/SKILL.md
```

### 方式 B：git clone（想跟着更新用这个）

```bash
git clone https://github.com/myownJimmy/myownJimmy-decision-report-downloader.git \
  ~/.workbuddy/skills/decision-report-downloader
```

### 装完验证

```bash
ls ~/.workbuddy/skills/decision-report-downloader/SKILL.md
```

有文件就对了。然后**重启（或刷新）WorkBuddy 客户端**，新技能才会被加载。

---

## 三、首次配置（只会发生一次）

直接在对话里说：

> 下载决策系统的报表

它会先检查配置，发现没配置过，然后问你**两个问题**：

### 问题一：账号和密码

> 首次使用请提供：① 决策系统账号和密码；② 要下载的报表路径（可多份，每行一个）。格式参考：`2026年数字指标-品牌数据指标-品牌销售出货总表`。

把账号密码直接回复给它就行。密码会被存到本机一个权限 600 的文件里，不会出现在对话记录里，也不会进仓库（详见[第八节](#八凭据与安全)）。

### 问题二：要下载哪些报表

**报表路径必须和决策系统左侧目录树的层级一致**，格式是「一级目录 / 二级目录 / 报表名」，用 `/` 或 `-` 分隔都行（脚本会自动识别）。

参考示例：

```
2026年数字指标-品牌数据指标-品牌销售出货总表
```

这等价于：

```
2026年数字指标/品牌数据指标/品牌销售出货总表
```

最后一节是报表名，前面的都是要逐级点开的目录。

> **怎么确认路径对不对？** 打开决策系统，从左边目录树一级一级点下去，把每一级的名字按顺序连起来就是了。层级写错会在下载时报"找不到报表"，用 `report list` 看一眼就能对照。

### 配好了吗？

```bash
python3 ~/.workbuddy/skills/decision-report-downloader/scripts/config_manager.py show
```

能看到账号、报表清单、微盘文件夹等信息（密码显示为 `******`），就说明配置成功了。

---

## 四、日常使用：怎么说

不用记命令，正常说话就行。它认这些说法：

| 你说 | 它做什么 |
|---|---|
| 「下载决策系统的品牌销售出货总表」 | 下载该报表 → 上传微盘 → 结束（默认不发提醒） |
| 「下载今天的报表」「更新一下品牌数据指标」 | 同上（按你配置的报表清单） |
| 「批量下载这几份报表并传到微盘」 | 清单里的报表逐份下载、批量上传，保存完成即结束 |
| 「这次只下载 XX 报表」 | 只下这一份，**不改**你的配置清单 |
| 「以后加上 XX 报表」「不再下载 XX 了」 | 永久修改配置清单 |
| 「我要 11 月的报表，11月1号到11月30号」 | 按你给的范围下载（需开启日期询问模式） |

### 它内部会做这三步

1. **打开决策系统** —— 已经是登录态就直接跳过登录
2. **逐份报表**：展开目录 → 打开报表 → 点"查询" → 等数据加载 → `导出 → Excel → 原样导出`
3. **上传微盘** —— 放到指定文件夹，没有这个文件夹会自动建；保存完成即结束

> 到这里整个流程就结束了，**默认不会发企业微信提醒消息**，也不会再找你确认。想收到提醒的话见[第五节第 4 点](#4-企业微信提醒默认关闭)。

> 为什么一定要走"原样导出"？因为"分页导出"会把数据按页拆开，行数一多就丢数据。"原样导出"才是完整的一张表。

---

## 五、下载完，东西都存哪了

一次运行结束，会有**三个地方**留下痕迹（本地下载目录、企业微信微盘、本地台账；企业微信提醒默认不发，见下方第 4 点）：

### 1. 本机下载目录

默认 `~/Downloads/`，文件名是报表名加下载时刻时间戳，例如 `品牌销售出货总表_20261209_183944.xlsx`（时间戳格式 `年月日_时分秒`）。这样每次下载都是独立文件，不会被上一次覆盖，方便对比不同批次的数据。

想改成不带时间戳的固定文件名（`品牌销售出货总表.xlsx`，每次覆盖）：

```bash
python3 ~/.workbuddy/skills/decision-report-downloader/scripts/config_manager.py \
  set download.timestamp false
```

想换位置：

```bash
python3 ~/.workbuddy/skills/decision-report-downloader/scripts/config_manager.py \
  set download.dir "~/Desktop/报表"
```

### 2. 企业微信微盘

默认放在机器人自己共享空间下的 `品牌数据指标` 文件夹里。文件夹不存在会自动创建。

想换文件夹：

```bash
python3 ~/.workbuddy/skills/decision-report-downloader/scripts/config_manager.py \
  set wedrive.folder "我的报表"
```

> 注意：机器人**只能写自己的共享空间**，写不了别人和你的个人空间。所以如果你指定的空间没权限，会上传失败。

### 3. 本地台账（下载历史）

每次都会追加一条记录到：

```
~/.workbuddy/decision-report-downloader/download_ledger.jsonl
```

每行一条，包含：时间、报表路径、日期范围、本地路径、微盘路径。**想知道"上周那份报表到底存哪了"，翻这个文件比翻聊天记录快。**

```bash
# 看最近 5 条下载记录
tail -5 ~/.workbuddy/decision-report-downloader/download_ledger.jsonl
```

### 4. 企业微信提醒（默认关闭）

**默认不发提醒**：下载并保存到微盘后流程就结束了，不会给你推消息，也不会找你确认——这正是省事的地方。

如果你确实想每次收到一条汇总消息（下载了哪几份、存在哪里），可以手动开启：

```bash
python3 ~/.workbuddy/skills/decision-report-downloader/scripts/config_manager.py \
  set notify_wecom true
```

想再关掉就改回 `false`。

---

## 六、改配置速查（常见场景）

所有命令都在这个目录下：`~/.workbuddy/skills/decision-report-downloader/scripts/`

下面为了好读，省略了前缀，实际执行时请写全路径，或者先 `cd` 过去。

| 我想… | 命令 |
|---|---|
| 看当前配置 | `config_manager.py show` |
| 看配了哪些报表 | `config_manager.py report list` |
| 加一份报表 | `config_manager.py report add "2026年数字指标/品牌数据指标/XX报表"` |
| 删一份报表 | `config_manager.py report remove "品牌销售出货总表"` |
| 改账号 | `config_manager.py set account "新账号"` |
| 改密码 | `config_manager.py set password "新密码"` |
| 改成固定日期范围 | `config_manager.py set date.mode custom` + `set date.start 2026-11-01` + `set date.end 2026-11-30` |
| 每次跑都问日期 | `config_manager.py set date.mode ask_each_run` |
| 恢复系统默认日期 | `config_manager.py set date.mode system_default` |
| 改微盘文件夹 | `config_manager.py set wedrive.folder "文件夹名"` |
| 关掉微盘上传（只下本地） | `config_manager.py set wedrive.upload false` |
| 开启企业微信提醒（默认关） | `config_manager.py set notify_wecom true` |
| 文件名不要时间戳（固定名、每次覆盖） | `config_manager.py set download.timestamp false` |
| 查配置文件在哪 | `config_manager.py path` |

### 日期范围的三种模式

| 模式 | 含义 | 适合谁 |
|---|---|---|
| `system_default`（默认） | 用系统预填的范围（通常是当月 1 号到今天），不动日期框 | 大多数日常场景 |
| `custom` | 用你写死的 `date.start` / `date.end` | 每月固定导上月数据 |
| `ask_each_run` | 每次运行前先问你起止日期 | 范围不固定 |

### 只下一次某份报表（不改配置）

```bash
python3 ~/.workbuddy/skills/decision-report-downloader/scripts/download_report.py \
  --only "品牌销售出货总表"
```

---

## 七、出问题怎么办

| 症状 | 原因 | 怎么处理 |
|---|---|---|
| 说"下载报表"没反应，或它一直重复问你账号 | 配置没存成功 | 跑 `config_manager.py exists`；退出码非 0 就重新 `init` |
| 提示登录失败 / 找不到登录框 | 账号密码错，或决策系统改版了 | 先用浏览器手动登录一次确认账号密码；能登进去但技能不行，说明页面结构变了，见下方"反馈" |
| 卡在验证码 / 二次确认 | 系统要求人工验证 | 按提示手动完成，登录态会被保留，下次就不用再登 |
| 「原样导出」菜单点不出来 | 报表数据还没加载完，导出按钮是灰的 | 重试一次；连续失败就手动打开报表看看是不是查询报错了 |
| 提示找不到某份报表 | 报表路径层级和目录树不一致 | `report list` 核对，改层级后 `report add` 重新加 |
| 微盘上传失败 | 目标空间没写权限 | 机器人只能写自己的共享空间，把 `wedrive.space` 留空让它自动检测 |
| 下载的文件是空的/行数少 | 日期范围内没数据 | 换成 `ask_each_run` 模式，手动指定一个有数据的时间段试试 |
| 企业微信没收到提醒 | 提醒默认就是关闭的；或开启后连接异常 | 这是默认行为，想收到就 `config_manager.py set notify_wecom true`；若已开启仍收不到，检查企业微信连接状态 |
| 报错 `bsk: command not found` | 没装浏览器自动化 | 装 `browser-skill` 技能 |
| 报错 `wecom-cli: command not found` | 没装企业微信插件 | 装 `wecom-unified` 插件 |
| 换电脑后又要重新填账号 | 配置存在本机，不跟着技能走 | 正常现象，重新跑一次首次配置即可（凭据不随包分发是刻意设计） |
| 文件名带了串数字，想去掉 | 默认开启时间戳后缀 | `config_manager.py set download.timestamp false` 即可关掉 |

> 排查通用套路：先跑 `config_manager.py show` 看配置对不对，再看 `download_ledger.jsonl` 看上次到底发生了什么。

---

## 八、凭据与安全

几个你可能会关心的点：

**密码存在哪？**

```
~/.workbuddy/decision-report-downloader/config.json
```

权限 600（只有你自己的账号能读）。**这个文件在技能目录之外**，所以你把技能打包发给别人、传到 GitHub，都不会带上你的账号密码。

**会不会被提交到 git？**

不会。仓库的 `.gitignore` 明确排除了 `config.json`、`*.env`、台账文件。仓库里的 `config.example.env` 只有占位符。

**聊天记录里会显示密码吗？**

配置类命令的 `show` 输出默认把密码打成 `******`。但请注意：你在对话里**第一次输入密码时**它确实出现在聊天记录中，这是免不了的，介意的话可以在配好后改一次密码。

**给了别人什么权限？**

这个技能能：用你的账号登录决策系统、下载你有权限看的报表、往机器人自己的微盘空间写文件、给你发企业微信消息。它**不能**：看别人的报表、删你的文件、给别人发消息。

---

## 九、卸载与重置

**只想清空配置重新来过**（保留技能）：

```bash
python3 ~/.workbuddy/skills/decision-report-downloader/scripts/config_manager.py reset
```

这会删掉配置文件（含账号密码、报表清单、台账设置）。下次使用会重新走首次配置。

**彻底卸载**：

```bash
rm -rf ~/.workbuddy/skills/decision-report-downloader
rm -rf ~/.workbuddy/decision-report-downloader      # 配置和台账，确认不要了再删
```

删完重启 WorkBuddy。

---

## 附：命令速查卡

```bash
S=~/.workbuddy/skills/decision-report-downloader/scripts

# 配置
python3 $S/config_manager.py show                          # 看配置（密码脱敏）
python3 $S/config_manager.py exists                        # 是否配置完成
python3 $S/config_manager.py init --account A --password P \
        --report "2026年数字指标/品牌数据指标/品牌销售出货总表"   # 初始化
python3 $S/config_manager.py report list                   # 报表清单
python3 $S/config_manager.py report add "路径"              # 加报表
python3 $S/config_manager.py report remove "报表名"          # 删报表
python3 $S/config_manager.py set date.mode ask_each_run    # 改日期模式
python3 $S/config_manager.py set download.timestamp false  # 文件名不加时间戳

# 执行（一般不用手敲，直接跟它说话就行）
python3 $S/download_report.py                              # 下载清单里全部报表
python3 $S/download_report.py --only "报表名"               # 只下一份
python3 $S/deliver_report.py "/path/a.xlsx" "/path/b.xlsx" # 上传微盘 + 生成提醒文案
```

---

**版本**：1.1.3 ｜ **许可证**：MIT ｜ **仓库**：<https://github.com/myownJimmy/myownJimmy-decision-report-downloader>

遇到文档没覆盖的问题，把 `config_manager.py show`（密码是脱敏的，可以放心贴）和报错原文一起发出来，比较好定位。
