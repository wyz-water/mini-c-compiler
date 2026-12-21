# 四人共同遵守的最小接口约定（草案）

修改本文件或 `shared/models.py` 前，请先在 Issue / PR 里讨论，并确保其他成员同步更新。

## A → B：Token

`Token(kind: str, lexeme: str, line: int, column: int)`

- `line`、`column` 均从 1 开始
- `lexeme` 始终是字符串，数字 `123` 的 lexeme 仍为 `"123"`
- 词法扫描器在末尾补充一个 `kind="EOF"` 的 Token
- Token 类型使用大写英文名称，不混用符号名与字面量

建议 Token 名称：
`INT IF ELSE WHILE READ WRITE IDENT NUMBER`
`PLUS MINUS MUL DIV LT GT LE GE EQ NE ASSIGN`
`SEMI COMMA LPAREN RPAREN LBRACE RBRACE EOF`

注意：这是团队内部约定，而不是教师规定的 Token 命名方式。
原项目附录允许的语言规则应以项目 PDF 为准。

约定的调用形式（待开发）：

```python
tokens = scanner.scan(source_code)  # -> list[Token]
```

## B → C：AST

使用 `ASTNode(kind, value=None, children=[])`。节点类型与孩子位置：

| kind | value | children |
|---|---|---|
| `Program` | 无 | 按顺序排列的语句 |
| `Block` | 无 | 按顺序排列的语句 |
| `VarDecl` | 变量名 | 0 或 1 个初始化表达式 |
| `Assign` | 被赋值变量名 | 1 个右侧表达式 |
| `If` | 无 | 条件、then 语句、可选 else 语句 |
| `While` | 无 | 条件、循环体 |
| `Read` | 变量名 | 无 |
| `Write` | 无 | 1 个表达式 |
| `BinaryOp` | 运算符（如 `+`、`>=`） | 左、右两个操作数 |
| `Identifier` | 变量名 | 无 |
| `Number` | 整数 | 无 |

Parser 返回上述精简 AST；与 C 的接口仍需按本文件开头的协作约定确认。`else` 绑定最近的未匹配 `if`，空程序和空块分别返回空的 `Program` 和 `Block`。数字节点的值为整数：转换前去除前导零，剩余有效数字仍受 Python 整数转换的 digit limit 约束。

调用 `from parser import parse` 后，`parse(tokens)` 接收 `Token` 序列并返回 `ASTNode`。每个 Token 的 `kind` 是非空字符串，`lexeme` 是字符串，行列是从 1 开始的整数；序列必须以恰好一个 `kind="EOF"`、`lexeme=""` 的 Token 结束。扫描器会补上 EOF。

语法错误和不符合输入契约的 Token 会引发 `parser.slr_driver.ParseError`，其 `phase`、`line`、`column`、`message` 可供调用方读取；语法错误位置是当前前瞻 Token 的位置。扫描阶段的非法字符引发 `lexer.scanner.LexicalError`，`phase` 为 `lexer`，与 Parser 错误区分。

在仓库根目录运行以下示例，使用项目虚拟环境读取 `examples/basic.mc`：

```bash
.venv/bin/python - <<'PY'
from pathlib import Path
from lexer.scanner import LexerGenerator
from parser import parse

scanner = LexerGenerator.from_json().build()
tokens = scanner.scan(Path("examples/basic.mc").read_text(encoding="utf-8"))
ast = parse(tokens)
print(len(tokens), tokens[-1].kind, tokens[-1].line, tokens[-1].column)
print(ast.kind, [child.kind for child in ast.children])
PY
```

预期输出：

```text
17 EOF 4 1
Program ['VarDecl', 'Assign', 'Write']
```

可在仓库根目录运行以下验收命令：

```bash
.venv/bin/python -m pytest tests/test_grammar.py tests/test_first_follow.py tests/test_lr0.py tests/test_slr.py tests/test_slr_driver.py tests/test_mini_c_ast.py
.venv/bin/python -m pytest
```

这些测试覆盖非 mini-C 文法、悬挂 `else`、语法错误和 AST。语法规则格式及加载器的推断限制见 [`rules/README.md`](../rules/README.md)。

## C → D：三地址代码

使用 `Quadruple(op, arg1, arg2, result)`。
例如 `t1 = 3 * 4` 可表示为 `Quadruple("*", 3, 4, "t1")`。

调用形式（已实现）：

```python
from compiler import generate

quadruples = generate(ast)  # -> list[Quadruple]
```

跳转、标签、读写四元式的 op 命名已由 C 与 D 确认定稿，
见 [三地址代码四元式约定](ir_ops.md)。

## D：可视化、输出与测试

- AST 可先消费模拟的 `ASTNode` 对象，不必等待 B 的分析器完成
- `output/` 中的自动生成文件暂不纳入 Git，答辩前按要求保存展示结果
- 使用 `python -m pytest` 运行自动化测试
- AST 图片可使用 Graphviz 绘制，构造 AST 的算法仍需团队自主编写

## 错误报告

A 与 B 最低要求报告 `phase`, `line`, `column`, `message`。
具体异常类可在后续 PR 中统一定义。
