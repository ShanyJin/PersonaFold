# 开发接入与复核

[English](integration.en.md) · [项目首页](../README.zh-CN.md)

## 分步调用

从源码根目录执行下列命令。请先用虚构示例操作。正式使用要将路径换成单独的私有路径。双人顺序按命令中文件列出的顺序和文件内部顺序，程序不猜时区，不跨文件自动配对。

```sh
python skills/personafold/scripts/personafold.py inspect examples/chat.txt
python skills/personafold/scripts/personafold.py prepare examples/chat.txt --person 岚 --partner 秋禾 --lang zh --notes examples/background.md --work ../example-private
python skills/personafold/scripts/personafold.py build --work ../example-private --analysis examples/analysis.json --out ../example-profile
python ../example-profile/runtime.py check
```

`inspect` 只输出发送者和条数。`prepare` 给每条非空消息分配编号并分批。附加笔记的记录类型是 note。来源索引只保存在工作区，其中 CSV、TSV、JSON 标注记录位置，纯文本标注行号。`build` 读取分析对象、检查引用、回填实际对话、生成档案，拒绝覆盖现有目录或在工作区内部建档。

真实任务由 Skill 根据 [提取协议](../skills/personafold/references/extract.md) 生成自己的 analysis.json。脚本也能调用本机服务。以下两步可以用来恢复一次中断的 `auto`，路径以 README 中的 my-profile 为例。

```sh
python skills/personafold/scripts/personafold.py analyze --work ../my-profile/private --model MODEL --output ../my-profile/private/analysis.json
python skills/personafold/scripts/personafold.py build --work ../my-profile/private --analysis ../my-profile/private/analysis.json --out ../my-profile/profile
```

已完成的批次保存在 private/extracts，模型名、端口、提示和本批材料一致时可复用。检查报错批次后再续跑。analysis.json 已有时不要重复运行 analyze，改用 build 或选择一个新输出名。换模型后缓存是否命中以模型名和端口为准，若后端同名换了权重，重新准备一个工作区。

**不得将甲的 analysis.json 用于乙的工作区。** 记录号只在一次导入内有效。检查引用存在无法排除人为拿错文件。AI 的逐条结论仍需核对。复核中发现问题可修正 analysis.json，换新目录重建。新版本默认关闭生活推演。

## 在程序里使用

将生成的 profile 作为独立的受信任目录。程序由本项目生成，不运行聊天附件里的脚本。只从你自己核对过的源码生成 runtime.py。作为第三方收到别人的档案时，先检查资料和代码，再决定是否使用。

```python
# 从生成的 profile 目录导入
from runtime import Session, local_generate

def respond(messages):
    return local_generate(messages, model="YOUR_LOCAL_MODEL", port=11434)

chat = Session(full=True)
try:
    print(chat.reply("当时约的是几点？", respond))
finally:
    chat.close()
```

也可以传入自己的 respond 函数。它只接收本轮 messages，并返回一个字符串。每次请求由一条系统提示、最近至多 12 轮对话和本轮输入组成。不传旧会话标识，不分配写入档案的工具。每个用户、每段关系和每段会话分别创建 Session，不要多线程共用一个实例。

- 模式切换通过 `runtime.py mode on` 或 `mode off` 写入一份新的入口，配置无效就拒绝启动。每次切换都有新标识，即便从关切到开又切回关，旧会话也不能再用。
- 每次生成前后核对入口和已载入资料。发现变化则丢弃当前实例的历史并报错。重建会话才能继续。聊天文本无法调用模式切换命令。
- 运行端只把所选规则和指定资料传给生成函数。`prompt` 选取共同记忆及三份高频资料，`--full` 追加个人经历与跨场合表现。私有复核单和聊天归档均不加载。
- 上述隔离发生在这个程序里。请勿给聊天模型任意终端权限。若程序外有日志、长期记忆、云端助手或有状态模型服务，还要单独设置数据隔离。

## 测试和发布

在仓库根目录执行 `python -B -m unittest discover -s tests -v`。测试使用临时目录和本机模拟端点，不依赖 API 密钥。模拟端点只检查接口和控制流程，不评价真实模型的提取效果。

发布前核对 `git ls-files`。本地演示输出、真人数据和导出提示都不应进入版本库。建议从已核对的提交生成 ZIP，不直接压缩工作目录。根目录的 MIT 许可适用于源码和技能文档，分发独立 Skill 时同样带上许可。
