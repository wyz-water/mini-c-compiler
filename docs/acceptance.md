# 答辩演练与验收记录

基线为 feature/integration 的 dcc669c，Windows、Python 3.12.10。以下记录只覆盖实际运行的阶段。答辩安排为演讲 10 分钟，问答 5 分钟。

## 从规则到输出

1. 先打开 rules/lexer.json 和 rules/parser.json。说明词法规则的顺序、关键字和标识符的优先关系，以及产生式编号与 AST 归约的关联。
2. 在仓库根目录激活虚拟环境。运行 python main.py examples/basic.mc。入口先通过 LexerGenerator.from_json().build() 构造扫描器。parse 首次加载文法并构建 SLR 表。当前 mini-C 的 AST 构造依赖原产生式编号，修改文法后需要重新验证。
3. 打开终端打印的目录。对照 tokens.txt 中的行列、类型、原文和 EOF，打开 ast.html 展示声明、赋值与输出。basic.mc 应有 17 个 Token，含 EOF。
4. 正式答辩再运行覆盖所有语句的综合源文件。每次在新目录中保存源文件副本、tokens.txt、ast.html、ast.dot 和真实中间代码。HTML 可离线展示。output 受 Git 忽略，需另行备份。
5. 用 examples/errors/illegal.mc 和 examples/errors/missing_semi.mc 展示错误定位，并打开 errors.txt。缺少分号时语法分析器标出发现问题的前瞻符号。

## 综合验收基线

本地演练在 examples/control.mc 前增加变量 x 的整型声明并初始化为 2，再读入 x。分支比较 x 与 5，循环比较 x 与 10，每轮执行加一赋值。此样例用于检查语法结构，未执行输入输出。团队定稿时可改用有明确计算目的的自编程序。

| 检查 | 实测 |
| --- | --- |
| 生成分析表 | 424 个 ACTION 项、107 个 GOTO 项 |
| 扫描综合源程序 | 46 个 Token，含 EOF |
| 可视化 | AST 遍历及 HTML 均为 22 个节点，含声明、赋值、分支、循环、读、写 |
| 非法字符 | lexer，第 1 行第 9 列 |
| 缺分号 | parser，第 2 行第 1 列 |
| write 中连续比较 a < b < c | parser，第 1 行第 13 列，第二个小于号 |
| python -m pytest -q -rs | 154 通过，1 跳过，等待真实 IR |

## C 接入后的放行条件

- 确认 compiler.generate 已导出。前端模式退出码也可能为 0，不能只看退出码。
- 运行 python -m pytest tests/test_control_flow.py -v，确认 test_actual_control_ir 执行且通过。14 条四元式只适用于原始 control.mc。
- 对综合程序检查 quadruples.txt、tac.txt。先计算比较结果，再用 JZ 跳到假分支或循环出口。检查循环回跳、标签定义、赋值方向和读写位置。
- 重新执行全套测试，保存实际结果并记录提交号。若 IR 尚不可用，演示材料须明确标明缺项。
