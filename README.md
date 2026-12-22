# mini-C 编译器

输入一段 mini-C 源码，程序会列出单词符号（Token）、画出抽象语法树（AST），并生成四元式和三地址代码。源码有错时，程序会标出出错的行和列。编译到中间代码就结束了，所以看到 `read(n)` 时，界面不会让你输入数字。

## Windows 上怎么打开？

1. 下载并解压项目，或用 Git 克隆仓库。打开能同时看到 `gui.py`、`main.py` 和 `requirements.txt` 的文件夹。下文的“项目目录”都指这里。
2. **双击 `start-gui.cmd`**。如果 Windows 隐藏了扩展名，找名为 `start-gui` 的命令脚本。新电脑先安装带 Tcl/Tk 的 Python 3.11 或 3.12，安装时勾选将 Python 加入 PATH，让系统能找到 `python` 命令。
3. 首次启动时，脚本会在项目内创建 `.venv`，缺少绘图库时会联网安装下表中的两个包。请等安装完成。以后双击同一个文件即可，使用已有环境时不需要重复安装。
4. 看到 **Mini-C 编译工作台** 窗口就启动成功了。左边是求和示例 `sum.mc`，右边是语法树。底部应显示 **55 个 Token、18 条指令**。

只想打开窗口，做到这里就够了。窗口旁边的命令行用于显示启动信息，使用期间请保留它。

### 第一次试用

- **编辑并编译**：在左侧修改源码，按 **F5** 或点“编译”。编辑后旧结果会清空，重新编译后才显示新结果。
- **看懂右侧标签**：在 AST 页拖动或滚轮缩放树图。Token 页显示每个单词的原文、类型和位置，双击一行可跳到源码。四元式页按操作符、两个参数、结果分列，三地址代码页把同一批指令写成易读的形式。
- **试一次报错**：从左上角选择 `missing_semi.mc`。程序在第 2 行开头发现语法错误。给第 1 行末尾补上分号，按 F5，应该生成 2 条指令。
- **打开和保存**：Ctrl+O 打开 UTF-8 源文件，Ctrl+S 另存为。点“结果目录”查看本次编译生成的文件。

## 依赖是什么？哪些需要安装？

依赖就是程序运行或测试时用到的其他软件。项目把需要用 pip 安装的两个 Python 包和版本范围写在 [requirements.txt](requirements.txt) 中。

| 名称 | 用途 | 怎么安装 |
| --- | --- | --- |
| Python | 运行项目中的 Python 代码 | 在电脑上安装一次，建议 3.11，已在 3.12 上测试 |
| Tkinter / Tcl/Tk | 创建桌面窗口、编辑器和树图 | Windows 的 Python 安装器中勾选 Tcl/Tk 和 IDLE，无需用 pip 安装 |
| graphviz（Python 包，0.20 至低于 1） | 生成 AST 的 DOT 文件，命令行和界面启动时都会导入 | 启动脚本自动安装，或使用下方第 3 步 |
| pytest（8 至低于 10） | 自动检查编译结果是否符合预期，日常打开界面不用运行它 | 与 graphviz 一起安装 |
| Graphviz 桌面软件中的 dot 命令 | 把 DOT 文件转成 PNG 图片 | 可选。只有需要 PNG 时才安装并将其 bin 目录加入 PATH。界面树图和 HTML 都不依赖它 |

## 想手动启动，或双击失败了？

Windows 下在项目目录的文件资源管理器地址栏输入 `powershell`，按回车。这样打开的终端已经位于正确的文件夹。**如果已经有能用的 .venv，直接执行第 4 步。**

### 1. 检查电脑能否找到 Python

```powershell
python --version
```

应显示 Python 版本号。若提示找不到命令或跳到应用商店，请先安装 Python 并配置 PATH，再重新打开 PowerShell。

### 2. 第一次使用时，创建项目专用的 Python 环境

```powershell
python -m venv .venv
```

这会创建一个叫 `.venv` 的文件夹，把本项目的包和其他项目分开。下面直接指定这个文件夹里的 Python，不需要激活环境，也不用修改 PowerShell 执行策略。

### 3. 第一次使用时，安装依赖

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

`pip` 是 Python 的包安装工具，`-r` 表示按指定文件里的清单安装。出现 `Successfully installed` 表示安装成功，`Requirement already satisfied` 表示已经装好。遇到 `No module named graphviz` 时也可重跑这一步。

### 4. 打开图形界面

```powershell
.\.venv\Scripts\python.exe gui.py
```

这条命令启动桌面窗口。若提示缺少 `_tkinter`，请通过 Python 安装器补装 Tcl/Tk。若提示找不到 `gui.py`，请检查当前文件夹。

### macOS / Linux

在项目目录打开终端。前两行只在首次配置时运行，第三行用于日常启动。需要桌面环境和支持 Tkinter 的 Python。

```bash
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python gui.py
```

## 不打开窗口，怎么编译文件或跑测试？

`gui.py` 打开窗口，`main.py` 编译一次文件、保存结果后就退出。下面每行是一个独立操作，按需选一行运行。macOS / Linux 请将命令开头的 `.\.venv\Scripts\python.exe` 换成 `.venv/bin/python`。

| 想做什么 | Windows PowerShell 命令 | 预期结果 |
| --- | --- | --- |
| 编译默认示例 | `.\.venv\Scripts\python.exe main.py` | 读取 examples/basic.mc，生成 4 条指令 |
| 编译求和示例 | `.\.venv\Scripts\python.exe main.py examples/sum.mc` | 生成 18 条指令。把文件名换成自己的路径即可编译其他文件 |
| 指定保存位置 | `.\.venv\Scripts\python.exe main.py examples/control.mc -o output` | `-o` 后面是输出目录，此例生成 14 条指令 |
| 检查词法报错 | `.\.venv\Scripts\python.exe main.py examples/errors/illegal.mc` | 故意输入非法字符，预期报错在第 1 行第 9 列 |
| 检查语法报错 | `.\.venv\Scripts\python.exe main.py examples/errors/missing_semi.mc` | 故意漏写分号，预期报错在第 2 行第 1 列 |
| 运行自动化测试 | `.\.venv\Scripts\python.exe -m pytest -q -rs` | 检查各模块和集成流程。`-q` 精简输出，`-rs` 显示跳过原因。关注 failed 和 skipped 的数量 |

两个错误示例的退出码应为 1，说明程序检测到了预设错误。

## 编译结果保存在哪里？

每次编译都会在 `output/` 下新建独立子目录。命令行会打印具体路径，图形界面可点击“结果目录”。源文件快照为 `source.mc`。扫描成功后生成 `tokens.txt`，语法分析成功后生成浏览器可打开的 `ast.html` 和绘图描述 `ast.dot`。如果系统能找到 dot，还会尝试导出 `ast.png`。中间代码保存在 `quadruples.txt` 和 `tac.txt`。词法或语法错误写入 `errors.txt`。

开发和答辩可参考[接口文档](docs/interfaces.md)、[四元式约定](docs/ir_ops.md)和[验收记录](docs/acceptance.md)。

## 协作约定

- `main`：已审核、可集成的代码
- `feature/lexer`：词法分析器生成器
- `feature/parser`：语法分析器生成器
- `feature/ir`：AST 与三地址代码
- `feature/integration`：集成、可视化和测试
- 功能开发从 `main` 创建分支，通过 PR 合并
- PR 链接对应 Issue，至少一位其他成员评审
- 先读 `docs/interfaces.md`，修改共享接口需全组讨论

## 目录说明

| 路径 | 作用 |
|---|---|
| `shared/` | 公共 Token / AST / Quadruple 类型 |
| `lexer/` | 词法分析器生成与扫描 |
| `parser/` | 文法读取、SLR(1)、AST 构造 |
| `compiler/` | AST 到三地址代码翻译 |
| `visualizer/` | AST 图像导出 |
| `rules/` | 词法与语法规则（团队自行录入、校验） |
| `tests/` | 单元测试及集成测试 |
| `examples/` | mini-C 测试程序 |
| `output/` | 自动生成的结果（默认不纳入版本库） |
| `docs/` | 接口及设计决策 |

## 学术规范

核心编译算法须由团队理解并自主实现。README 与公共接口模板不替代算法实现。

