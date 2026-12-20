# 答辩演练与验收记录

基线为 feature/integration 的 45ab709，Windows、Python 3.12.10。以下记录只覆盖实际运行的阶段。答辩安排为演讲 10 分钟，问答 5 分钟。

## 从规则到输出

1. 先打开 rules/lexer.json 和 rules/parser.json。说明词法规则的顺序、关键字和标识符的优先关系，以及产生式编号与 AST 归约的关联。
2. 在仓库根目录激活虚拟环境。运行 python main.py examples/basic.mc。入口先通过 LexerGenerator.from_json().build() 构造扫描器。parse 首次加载文法并构建 SLR 表。当前 mini-C 的 AST 构造依赖原产生式编号，修改文法后需要重新验证。
3. 打开终端打印的目录。对照 tokens.txt 中的行列、类型、原文和 EOF，打开 ast.html 展示声明、赋值与输出。basic.mc 应有 17 个 Token，含 EOF。
4. 正式答辩再运行覆盖所有语句的综合源文件。每次在新目录中保存源文件副本、tokens.txt、ast.html、ast.dot 和真实中间代码。HTML 可离线展示。output 受 Git 忽略，需另行备份。
5. 用 examples/errors/illegal.mc 和 examples/errors/missing_semi.mc 展示错误定位，并打开 errors.txt。缺少分号时语法分析器标出发现问题的前瞻符号。

## 桌面演示

运行 python gui.py。拖动或缩放默认树图，双击 Token 行定位原文，切换到四元式和三地址代码。选择 missing_semi.mc，在第一行末尾补分号，按 F5，确认从语法错误恢复并生成两条指令。图形测试在无 Tk 或无显示环境时会跳过，答辩电脑需实际运行。

## 综合验收

在项目根目录运行 `python main.py examples/sum.mc`。程序声明 n 和 sum，读入 n。负数分支输出 0，否则在循环里累加并递减 n，最后输出 sum。命令行只生成中间代码，不会提示输入 n。

| 检查 | 实测 |
| --- | --- |
| 求和样例 | 55 个 Token（含 EOF）、28 个 AST 节点、18 条四元式和 18 行三地址代码 |
| basic.mc | CLI 测试逐行核对 4 条真实四元式与三地址代码 |
| control.mc | test_actual_control_ir 逐条核对 14 条真实四元式 |
| python -m pytest -q -rs | 173 通过，0 跳过 |
| 错误样例 | 非法字符定位 1 行 9 列，缺少分号定位 2 行 1 列 |

展示时并排打开 source 文件 examples/sum.mc、tokens.txt、ast.html、quadruples.txt 和 tac.txt。解释 t1 判断负数，JZ 在条件为假时跳至 L1。L3 是循环入口，回跳后重新计算 t2。L4 后输出累加结果，L2 是整个分支的出口。负数路径直接跳到 L2，避免重复输出。

另用临时脚本模拟执行此次导出的四元式，输入 -3、0、1、5、100，分别得到 0、0、1、15、5050。模拟器未随项目交付。此项检查只覆盖该示例，不代表已实现机器码生成。
