# mini-C Compiler

编译原理课程项目。编译器读取 JSON 格式的词法规则和上下文无关文法，将 mini-C 源程序转换为 Token 序列、抽象语法树（AST）和三地址代码。提供桌面界面和命令行两种入口，支持词法与语法错误定位。当前版本仅生成中间代码，不执行源程序。

- **词法分析**：使用 Thompson 构造法、子集法和 DFA 最小化算法生成扫描器。
- **语法分析**：计算 FIRST/FOLLOW 集，构造 LR(0) 项目集和 SLR(1) 分析表，归约时生成 AST。
- **中间代码生成**：遍历 AST，生成表达式、赋值、分支、循环及输入输出语句对应的四元式。

## 环境与依赖

推荐 Python 3.11，已在 Windows 和 Python 3.12 下测试。Python 包的版本约束见 [requirements.txt](requirements.txt)。

| 依赖 | 用途 | 安装方式 |
| --- | --- | --- |
| `graphviz`（Python 包） | 生成 AST 的 DOT 描述，两种入口均需要 | 随项目依赖安装 |
| `pytest` | 运行单元测试和集成测试 | 随项目依赖安装 |
| Tkinter | 桌面图形界面 | 通常随 Python 提供，仅 GUI 需要 |
| Graphviz（系统程序） | 将 AST 导出为 PNG | 可选，需确保 `dot` 在 PATH 中 |

## 安装

在仓库根目录执行。首次使用时创建虚拟环境，后续打开新终端时只需重新激活。

**Windows PowerShell**

```powershell
python -m venv .venv                # 创建项目虚拟环境
.\.venv\Scripts\Activate.ps1        # 在当前终端激活虚拟环境
python -m pip install -r requirements.txt  # 安装运行和测试依赖
```

**macOS / Linux**

```bash
python3 -m venv .venv              # 创建项目虚拟环境
source .venv/bin/activate          # 在当前终端激活虚拟环境
python -m pip install -r requirements.txt  # 安装运行和测试依赖
```

## 使用方式

以下命令均在仓库根目录、已激活的虚拟环境中执行。图形界面和命令行可独立使用。

### 图形界面

```bash
python gui.py
```

启动编辑器并自动编译 [求和示例](examples/sum.mc)。按 F5 重新编译当前源码，切换标签页查看 AST、Token、四元式和三地址代码。树图支持拖动和缩放，双击 Token 可定位源码。

Windows 下也可直接运行 `.\.venv\Scripts\python.exe gui.py`，无需激活虚拟环境。

### 命令行

```bash
python main.py                         # 编译默认示例 examples/basic.mc
python main.py examples/sum.mc         # 编译指定源文件
python main.py examples/control.mc -o output/control  # 指定结果保存目录
```

命令行每次编译一个 UTF-8 源文件，完成后打印结果路径并退出。求和示例应生成 55 个 Token（含 EOF）和 18 条四元式。

### 输出文件

每次编译在 `output/` 或 `-o` 指定的目录下创建独立子目录。图形界面可通过“结果目录”打开。

| 文件 | 内容 |
| --- | --- |
| `source.mc` | 本次编译的源码快照 |
| `tokens.txt` | Token 类型、原文及行列位置 |
| `ast.html`、`ast.dot` | 离线 AST 树图及 Graphviz 描述文件 |
| `ast.png` | 可选的 AST 图片，需系统提供 `dot` |
| `quadruples.txt`、`tac.txt` | 四元式及对应的三地址代码 |
| `errors.txt` | 词法或语法错误的阶段、位置及源码片段，仅出错时生成 |

## 测试

运行全部自动化测试，精简输出并列出跳过测试的原因。

```bash
python -m pytest -q -rs
```

以下命令用于单独验证错误定位，预期退出码均为 1。

```bash
python main.py examples/errors/illegal.mc       # 非法字符，第 1 行第 9 列
python main.py examples/errors/missing_semi.mc  # 缺少分号，在第 2 行第 1 列检测到
```

## 相关文档

[模块接口](docs/interfaces.md) · [规则文件格式](rules/README.md) · [四元式约定](docs/ir_ops.md) · [验收记录](docs/acceptance.md)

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

