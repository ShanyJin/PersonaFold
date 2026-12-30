# 使用指南与开发接入

[English](integration.en.md) · [项目首页](../README.zh-CN.md)

## 先用示例试一遍

在仓库根目录运行 `python demo.py --lang zh`。英文版使用 `python demo.py`。演示使用虚构的聊天和预先整理的分析结果，无需模型或密钥。再次运行时另选目录，例如 `python demo.py --lang zh 第二次演示`。

## 在 Agent 工具里使用

把 [PersonaFold](../skills/personafold) 放进支持本地文件读写和 Python 3.10 或更高版本的 Agent 工具。把获准使用的聊天资料交给建档 Agent，说清模拟谁、与谁对话。档案语言跟随请求，聊天原话保留原语言。

唯一需要选择的设置是生活推演。Agent 会询问并代为设置。已经说明的选择直接采用。无法提问时默认关闭，建档后再提醒。日后直接请建档 Agent 切换，另开会话生效。角色对话里的消息不能修改设置。

以下命令供开发者调试和接入时使用。

`build` 和 `auto` 都接受 `--simulation off`（默认）或 `--simulation on`。只有明确要求允许虚构个人日常时才开启。两种模式都允许自然的情感反应，都不允许编造共同经历。

### 两层资料的取舍

始终创建同样的两个目录。只有一段关系的资料时，把能独立核实的自述和生平放进人物层，保留语境。单独对这个人展现的反应留在关系层。若缺少其他场合的观察，明确留空。建档人可补一件具体经历，不需要选择架构或再交其他人的聊天记录。

### 如何核对生活推演

分别试“你今天做什么了”“我是问现实里，上午去过车站吗”“如果今天休息，你想做什么”。在关闭推演时，第一句可以从当下的对话接起。第二句需要事实依据。第三句可以表达假设。开启推演也不允许把想象说成真人行程。比较时另开新会话，先看身份、语气和是否捏造，再看回复长短。

### 建档时的问答范文

用户可以按“对方发问、本人回答”的顺序写几组。用双方名字或问、答标明角色，可另起一行补充“说明”。Agent 把范文另存为 UTF-8 文件，建档命令加 `--dialogue FILE`。用 `--aliases 本人 对方` 指定展示名，避免出现账号。范文按 D 编号，历史原话按 M 编号。范文只供模仿，不生成共同往事。

使用 `python runtime.py check --strict` 做入口验收，材料不足时保留草稿。完整结构参见 [AGENTS.md 规范](../skills/personafold/references/entry.zh-CN.md)。

## 资料与隐私

- 只使用获准用于此目的的资料。程序尝试遮盖部分明显的联系方式、证件号和带标记的口令。姓名、地点、间接身份线索和敏感内容仍可能保留。
- 两个输出目录都含私人信息。分享时使用干净的项目压缩包。提交问题时不要上传真人档案、源聊天、来源索引或本机日志。
- 长聊天需要检查不同批次的矛盾。本机流程可以复用已校验的批次，生成时合并文字完全相同的观察。不同表述、遗漏和记录变更仍需要人核对。

## 使用本机模型

如果没有安装 Skill 的助手，也能通过本机模型自动处理。需要已有服务在 `127.0.0.1` 监听，支持 `POST /v1/chat/completions` 和 JSON 对象输出。把 `MODEL` 换成实际模型名，默认端口为 11434。

```sh
python skills/personafold/scripts/personafold.py inspect ../chat.txt
python skills/personafold/scripts/personafold.py auto ../chat.txt --person 岚 --partner 秋禾 --notes ../notes.md --lang zh --dest ../my-profile --model MODEL
```

- 没有补充笔记就省略 `--notes ../notes.md`。有多份笔记可以重复使用 `--notes`。
- `--person` 是要模拟的本人，`--partner` 是当前对话对象，两者需要和记录里的发送者名称完全一致。
- 在 `prepare` 或 `auto` 时用 `--lang zh` 生成中文档案，用 `--lang en` 生成英文档案。默认英文。模型按所选语言整理观察，原话样本保留源语言。
- `--port` 修改本机端口。`--chars` 控制每批字符预算，包含整理后的编号等字段，默认 12000，最少 500。
- 每段关系使用新的私人目录。程序拒绝覆盖已有目标，不下载模型，也不自动回退到云端接口。仍需检查本机模型服务自身是否转发请求或保留日志。

### 支持哪些数据

最简单的输入是 UTF-8 文本，每行一条消息，时间可省略。

```text
[2026-05-04 09:10] 秋禾：店家说三点有活动，改四点吧？
[2026-05-04 09:12] 岚：好，周日四点见。
```

| 格式 | 建议结构 |
| --- | --- |
| TXT、Markdown | `名字：消息` 或 `Name: message`，行首可加时间 |
| CSV、TSV | 首行使用 `sender`、`text` 和可选的 `time` |
| JSON | 消息对象数组，或包含 `messages` 数组的对象 |
| JSONL | 每行一个消息对象 |
| 补充笔记 | TXT 或 Markdown，每行一条观察，通过 `--notes` 单独传入 |

```json
{"sender":"岚","text":"好，周日四点见。","time":"2026-05-04 09:12"}
```

可按顺序指定多个聊天文件，或使用只包含目标对话的专用目录。程序不会推测时区或自动重排时间。遇到未映射的第三人会停止导入。群聊请先分离目标对话。当前版本只处理文字，原生聊天数据库、截图和语音需要先转换成有出处的记录。

## 从聊天记录到 Markdown

```text
获准使用的聊天与笔记
         │
      prepare ────── 编号、分批、保存私人来源索引
         │
   Skill 或本机模型 ── 提取观察、挑选回复编号
         │
       build ─────── 疑点进入私人复核单
         │
      profile/ ───── Agent 从 AGENTS.md 开始读取
```

AI 遵循[提取协议](../skills/personafold/references/extract.md)。程序检查记录格式、引用是否存在和部分归属规则。例如，不能只用对方的话来确定本人的性格。共同经历需要双方发言或补充材料支持。对话样本只能选择同一文件里紧接对方发言的本人回复。

真实存在的编号仍可能被错误解读。遇到反话、缺失语境、称呼更换或日期冲突，请核对原始记录。

### 最终生成什么

```text
my-profile/
├── private/                   只用于制作和复核，不交给对话模型
│   ├── sources.json           编号对应本机文件与行号或记录序号
│   ├── batches/               规范化消息
│   ├── extracts/              本机模型的分批缓存，使用时生成
│   ├── analysis.json          提取结果和样本编号
│   └── review-profile.md      疑点与人工复核清单
└── profile/                   可迁移的私人分身目录
    ├── AGENTS.md              人物、回应逻辑、范文、记忆与读取规则
    ├── persona/
    │   ├── profile.md         人物底色、兴趣与取舍
    │   ├── behavior.md        其他情境中的表现
    │   └── memory/life.md     个人经历
    ├── relationship/
    │   ├── profile.md         这两个人怎样相处
    │   ├── examples.md        选出的真实对话样本
    │   └── memory/shared.md          共同经历、约定与更正
    ├── media/INDEX.md         可选素材索引，默认不复制任何附件
    └── runtime.py             可独立使用的标准库运行程序
```

换聊天对象时，给新关系建一个独立目录。只复用授权范围允许跨关系使用的本人资料，分别保存每段关系的私人信息。

## 在另一个 Agent 里使用档案

复核后，将 `profile/` 目录整体交给新的 Agent，只授予读取权限。让它先读 `AGENTS.md`，再按需查阅两层资料。原始记录与复核单留在建档工作区。

### 开发调试命令

在生成的 `profile/` 目录中运行。

| 目的 | 命令 |
| --- | --- |
| 检查入口、文件和当前模式 | `python runtime.py check` |
| 用本机模型测试会话 | `python runtime.py chat --model MODEL` |
| 允许虚构自己的日常生活 | `python runtime.py mode on` |
| 回到依据现有资料的复刻模式 | `python runtime.py mode off` |
| 检索六份人物和关系资料 | `python runtime.py search 图鉴` |
| 找到一张获准使用的表情路径，不发送 | `python runtime.py pick 开心` |

## 分步调用

从源码根目录执行下列命令。请先用虚构示例操作。正式使用要将路径换成单独的私有路径。双人顺序按命令中文件列出的顺序和文件内部顺序，程序不猜时区，不跨文件自动配对。

```sh
python skills/personafold/scripts/personafold.py inspect examples/chat.txt
python skills/personafold/scripts/personafold.py prepare examples/chat.txt --person 岚 --partner 秋禾 --lang zh --notes examples/background.md --work ../example-private
python skills/personafold/scripts/personafold.py build --work ../example-private --analysis examples/analysis.json --out ../example-profile
python ../example-profile/runtime.py check
```

`inspect` 只输出发送者和条数。`prepare` 给每条非空消息分配编号并分批。附加笔记的记录类型是 note。来源索引只保存在工作区，其中 CSV、TSV、JSON 标注记录位置，纯文本标注行号。`build` 读取分析对象、检查引用、回填实际对话、生成档案，拒绝覆盖现有目录或在工作区内部建档。

真实任务由 Skill 根据 [提取协议](../skills/personafold/references/extract.md) 生成自己的 analysis.json。脚本也能调用本机服务。以下两步可以用来恢复一次中断的 `auto`，路径以上文的 my-profile 为例。

```sh
python skills/personafold/scripts/personafold.py analyze --work ../my-profile/private --model MODEL --output ../my-profile/private/analysis.json
python skills/personafold/scripts/personafold.py build --work ../my-profile/private --analysis ../my-profile/private/analysis.json --out ../my-profile/profile
```

已完成的批次保存在 private/extracts，模型名、端口、提示和本批材料一致时可复用。检查报错批次后再续跑。analysis.json 已有时不要重复运行 analyze，改用 build 或选择一个新输出名。换模型后缓存是否命中以模型名和端口为准，若后端同名换了权重，重新准备一个工作区。

**不得将甲的 analysis.json 用于乙的工作区。** 记录号只在一次导入内有效。检查引用存在无法排除人为拿错文件。AI 的逐条结论仍需核对。复核中发现问题可修正 analysis.json，换新目录重建。重新建档时如需推演，请明确传入相应选项。

## 在程序里使用

将生成的 profile 作为独立的受信任目录。程序由本项目生成，不运行聊天附件里的脚本。只从你自己核对过的源码生成 runtime.py。作为第三方收到别人的档案时，先检查资料和代码，再决定是否使用。

```python
# 从生成的 profile 目录导入
from runtime import Session, local_generate

def respond(messages):
    return local_generate(messages, model="YOUR_LOCAL_MODEL", port=11434)

chat = Session()
try:
    print(chat.reply("当时约的是几点？", respond))
finally:
    chat.close()
```

也可以传入自己的 respond 函数。它只接收本轮 messages，并返回一个字符串。每次请求由一条系统提示、最近至多 12 轮对话和本轮输入组成。不传旧会话标识，不分配写入档案的工具。每个用户、每段关系和每段会话分别创建 Session，不要多线程共用一个实例。

- 模式切换通过 `runtime.py mode on` 或 `mode off` 写入一份新的入口，配置无效就拒绝启动。每次切换都有新标识，即便从关切到开又切回关，旧会话也不能再用。
- 每次生成前后核对入口和已载入资料。发现变化则丢弃当前实例的历史并报错。重建会话才能继续。聊天文本无法调用模式切换命令。
- 本机测试会话默认读取入口、人物简介、关系简介和共同记忆。完整样本按需查阅。私有复核单和聊天归档均不加载。
- 上述隔离发生在这个程序里。请勿给聊天模型任意终端权限。若程序外有日志、长期记忆、云端助手或有状态模型服务，还要单独设置数据隔离。

## 测试和发布

在仓库根目录执行 `python -B -m unittest discover -s tests -v`。测试使用临时目录和本机模拟端点，不依赖 API 密钥。模拟端点只检查接口和控制流程，不评价真实模型的提取效果。

发布前核对 `git ls-files`。本地演示输出和真人数据都不应进入版本库。建议从已核对的提交生成 ZIP，不直接压缩工作目录。根目录的 MIT 许可适用于源码和技能文档，分发独立 Skill 时同样带上许可。
