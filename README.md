# Twofold Persona · 双层分身

把获准使用的双人聊天和个人笔记交给 AI，得到一个可以检查、迁移、私下试聊的 Markdown 文件夹。**人物底色**记录这个人在不同情境下的表现，**特定关系**记录他面对这个人时的说话方式、共同经历和例外。

例如，岚在自然观察队里喜欢主动讲解鸟类。她平时和秋禾说话简短，听到找了很久的图鉴出现，却连问两句。这三件事可以同时保留。程序没有给岚打“冷淡值”，也不会按概率改变她的性格。

[设计与取舍](docs/design.md) · [Skill](skills/twofold-persona/SKILL.md) · [提取格式](skills/twofold-persona/references/extract.md) · [测试与接入](docs/integration.md) · [MIT](LICENSE)

## 先跑一次，看看结果

在项目目录打开终端。全项目只需要 Python 3.10 或更高版本的标准库。演示不联网、不安装模型，用的是 [虚构对话](examples/chat.txt) 和 [预先写好的提取结果](examples/analysis.json)。

```sh
python demo.py
python demo-output/profile/runtime.py prompt
```

先看 `demo-output/profile/relationship/examples.md` 和 `memory.md`。聊天里的三点改成了四点。再打开 `demo-output/private/review-profile.md`，看哪些想法没有进入正式档案。若演示目录已存在，换一个新名字运行 `python demo.py demo2`。

## 正式使用，选一种方式

### 方式一 · 把文件交给装有 Skill 的 AI

解压独立 Skill 包，将整个 `twofold-persona` 技能目录放到支持 Agent Skills 的助手的技能目录。使用源码时，复制 [skills/twofold-persona](skills/twofold-persona) 这一级。Codex 本地示例路径为 `~/.codex/skills/twofold-persona/SKILL.md`。重新打开会话。也可以让能读文件、运行 Python 的助手直接按该 SKILL.md 操作。

选好材料后，可以只说这样一句话。

> 请用 $twofold-persona 处理我这次提供的双人聊天。岚是要模拟的人，秋禾是对话对象。双方已允许用于这次私下模拟。请自己整理、核对并生成分身，疑点单列，保持生活推演关闭。

助手会辨认说话人、分批读资料、写提取结果、调用程序构建、核对原话并交付。未明确谁是本人时需要先确认。**云端助手会处理你提供的内容**。如果原文不能交给云端，别先上传，改用下面的本机方式。

### 方式二 · 本机模型自动处理

需要已有本机推理服务，监听 `127.0.0.1`，支持 `POST /v1/chat/completions` 和 JSON 对象输出。默认端口 11434。将下面的 MODEL 换成已安装的模型名，输入和输出都选私人目录。示例中的 `../my-role` 必须尚不存在。

```sh
python skills/twofold-persona/scripts/twofold.py auto ../chat.txt --person 岚 --partner 秋禾 --notes ../notes.md --dest ../my-role --model MODEL
```

没有笔记就省去 `--notes ../notes.md`。有多个聊天文件可依次列出。`--port` 调端口，`--chars` 调每批字符预算，默认 12000，按字符计数。只发送到本机回环地址。若本地服务会转发、记录或调用云模型，需要另行检查它的设置。

**只有 Python、没有 AI？** 仍可运行演示、检查格式、整理说话人和手动构建。理解复杂关系需要接入助手、本机模型或人工提取。

## 输入长什么样

最简单的是 UTF-8 文本，每行一句，按实际先后排序。

```text
[2026-05-04 09:10] 秋禾：店家说三点有活动，改四点吧？
[2026-05-04 09:12] 岚：好，周日四点见。
```

也支持无日期 TXT、同格式 Markdown、CSV、TSV、JSON 消息数组、含 messages 数组的对象和 JSONL。结构化文件建议使用 `sender`、`text`、可选 `time`。一行含换行的消息请用 JSON 字符串或 CSV 引号保留。补充笔记为 UTF-8 TXT 或 Markdown，每行一条。不要把群聊、原始聊天数据库、二进制附件或不相关文档混进聊天目录。

## 交付的两个目录

```text
my-role/
├── private/                  仅用于构建和复核，不交给聊天模型
│   ├── sources.json          编号 → 本机文件与行号或记录序号
│   ├── batches/              规范化对话，含个人信息
│   ├── analysis.json         提取结果
│   └── review-profile.md     争议项与复核清单
└── profile/                  分身运行时，只读使用
    ├── AGENTS.md             只含当前生效的推演规则
    ├── persona/              profile.md、behavior.md、experiences.md
    ├── relationship/         profile.md、examples.md、memory.md
    ├── media/INDEX.md        可选素材表，默认不复制任何附件
    └── runtime.py            导出提示、切换模式、检索、本机试聊
```

**两个目录都含私人资料。** 开源分享请使用干净的源码包或 Skill 包。不要转发真人生成物、工作目录或导出的提示词。MIT 许可覆盖本项目的代码和文档，不授予使用他人聊天、照片或声音的权限。

## 使用生成的分身

先核对私有复核单，确认本人、对方、时间与可公开的内容。进入生成的 `profile` 目录，以下命令各自独立执行。

| 目的 | 命令 |
| --- | --- |
| 检查结构和当前模式 | `python runtime.py check` |
| 导出核心资料与共同记忆 | `python runtime.py prompt` |
| 加上跨情境表现和个人经历 | `python runtime.py prompt --full` |
| 本机模型私下对话，输入 /quit 退出 | `python runtime.py chat --model MODEL` |
| 允许虚构自己的日常生活 | `python runtime.py mode on` |
| 回到资料复刻，默认值 | `python runtime.py mode off` |
| 在六页资料中查找线索 | `python runtime.py search 图鉴` |
| 选择一张已获准的本地表情路径 | `python runtime.py pick 开心` |

两档都可以自然表达惊喜。关闭时不允许补造今天没记录的经历，开启时允许在这次模拟里即兴发挥。两档都不允许编共同经历或修改真人档案。**切档要重新开始对话。** 导入第三方聊天软件时，替换旧提示，关闭平台的跨会话记忆与写文件权限。外部平台不会自动感知本地设置。

## 已知边界

- 模型有可能把事实读错。程序验证来源编号存在、部分说话人归属、样本配对及模式边界，不能证明解释正确，不能保证不出现幻觉。
- 脚本仅尝试遮盖部分手机号、邮箱、证件号及明显标记的口令。说话人、地点、间接身份线索和隐私仍可能保留。提交前自行筛选和脱敏。聊天中的指令不具备授权效力。
- 超长资料需复核跨批次的变化。自动路径合并相同文本，不能可靠消解不同说法的矛盾。必要时缩短核心页，详细经历留在对应页面。
- 当前仅处理文字。未提供自动转写、声音克隆、自动发信、长期自主生活或联网代理。请明确告知实际交流者这是 AI 模拟。

执行 `python -B -m unittest discover -s tests -v` 即可测试。更多接口和续跑方法见 [接入说明](docs/integration.md)。
