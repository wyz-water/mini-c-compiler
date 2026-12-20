# mini-C Compiler (课程期末项目)

Python 3.11 开发的 mini-C 编译器课程项目。

## 已实现功能

- 读取词法规则，构造 NFA / DFA / 最小化 DFA，扫描源程序得到 Token
- 读取上下文无关文法，生成 SLR(1) 分析表并构造 AST
- 从 AST 生成三地址代码
- 展示 AST、错误报告、测试结果

## 图形界面

安装下方依赖后，在仓库根目录运行 `python gui.py`。Windows 如果未激活虚拟环境，可运行 `.\.venv\Scripts\python.exe gui.py`。需要带 Tkinter 的 Python 和桌面环境，无需启动 Web 服务。

- 默认打开并编译求和样例。可以切换内置样例、打开 UTF-8 文件（Ctrl+O）、编辑和另存为（Ctrl+S）。切换文件时会提示确认放弃未保存的修改。
- 按 F5 编译当前编辑区。AST 支持拖动和滚轮缩放，双击 Token 行可定位源码。切换到四元式、三地址代码页可查看同一次编译的中间代码。程序不执行 read 或 write。
- 选择错误样例查看错误行与底部诊断。编辑后旧结果清空，修复后重新编译。每次编译都会在 output 下保存独立的源码快照 source.mc 和分析结果，点击“结果目录”查看。

## 运行与验收

在项目根目录激活虚拟环境并安装下方依赖后运行。默认读取 examples/basic.mc。

```bash
python main.py
python main.py examples/control.mc -o output
python main.py examples/sum.mc
python main.py examples/errors/illegal.mc
python main.py examples/errors/missing_semi.mc
python -m pytest -q -rs
```

每次在输出目录创建独立子目录，路径打印在终端。正常输入可查看 tokens.txt、离线树图 ast.html 和 ast.dot。系统 PATH 中有 Graphviz 的 dot 时还会尝试生成 ast.png。

后两个错误示例预期退出码为 1，分别定位到第 1 行第 9 列和第 2 行第 1 列。终端和 errors.txt 显示错误阶段、行列、源码与指针。

### 中间代码联调

当前版本通过 compiler.generate(ast) 生成 quadruples.txt 和 tac.txt。参见[接口文档](docs/interfaces.md)、[四元式约定](docs/ir_ops.md)和[验收记录](docs/acceptance.md)。

按 C 提供的约定，比较结果存入临时变量再用 JZ 判断。赋值从 arg1 写入 result，LABEL 名在 arg1，JMP 和 JZ 的目标在 result。READ 写入 result，WRITE 读取 arg1。examples/control.mc 对应分支与循环示例，tests/test_control_flow.py 核对全部 14 条指令。

## 环境

建议统一使用 Python 3.11。

```bash
python -m venv .venv
# Windows PowerShell: .venv\Scripts\Activate.ps1
# macOS/Linux: source .venv/bin/activate
python -m pip install -r requirements.txt
python -m pytest
python main.py
```

Graphviz 的 Python 包不等于系统 `dot` 可执行程序。
后续需要输出 PNG 时，还需安装 Graphviz 软件并配置 PATH。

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

