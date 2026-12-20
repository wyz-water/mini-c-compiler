# 三地址代码四元式约定（C → D）

本文列出 AST 到三地址代码生成阶段（C 部分，`feature/ir`）产出的四元式 op 命名与字段含义。本约定已由 C 与 D 确认，作为最终版本；修改前需双方讨论并同步。

当前实现见 `compiler/ir_generator.py`，对外接口：

```python
from compiler import generate

quadruples = generate(ast)  # -> list[Quadruple]
```

## 通用约定

- 四元式结构：`Quadruple(op, arg1, arg2, result)`
- 表达式操作数（`arg1` / `arg2`）类型：`int`（数字字面量）或 `str`（变量名、临时变量、标签）
- 临时变量：`t1, t2, ...`，全局递增
- 标签：`L1, L2, ...`，全局递增
- 临时变量与标签会避开源码中出现的标识符（如用户定义了变量 `t1`，临时变量自动从 `t2` 起），因此不会与用户变量重名
- 运算类 op 的字符串直接沿用 AST 中的运算符 lexeme，不做二次映射

## 运算类

| op | arg1 | arg2 | result | 示例 |
|---|---|---|---|---|
| `+` `-` `*` `/` | 左操作数 | 右操作数 | 临时变量 | `('+', 'a', 3, 't1')` |
| `<` `<=` `>` `>=` `==` `!=` | 左操作数 | 右操作数 | 临时变量（比较结果） | `('>=', 'x', 7, 't1')` |

## 赋值

| op | arg1 | arg2 | result | 示例 |
|---|---|---|---|---|
| `=` | 源值 | — | 目标变量名 | `('=', 2, None, 'a')` |

方向：**源值在 `arg1`，目标变量在 `result`**。

## 输入输出

| op | arg1 | arg2 | result | 示例 |
|---|---|---|---|---|
| `READ` | — | — | 变量名 | `('READ', None, None, 'x')` |
| `WRITE` | 要输出的值 | — | — | `('WRITE', 'a', None, None)` |

## 控制流

| op | arg1 | arg2 | result | 示例 |
|---|---|---|---|---|
| `LABEL` | 标签名 | — | — | `('LABEL', 'L1', None, None)` |
| `JMP` | — | — | 目标标签 | `('JMP', None, None, 'L2')` |
| `JZ` | 条件 | — | 目标标签（条件为假时跳转） | `('JZ', 't1', None, 'L1')` |

## 完整示例

`examples/basic.mc`：

```c
int a = 2;
a = a + 3;
write(a);
```

生成的四元式：

```text
('=',  2,    None, 'a')
('+',  'a',  3,    't1')
('=',  't1', None, 'a')
('WRITE', 'a', None, None)
```

带分支与循环：

```c
if (x < 5) {
    write(x);
} else {
    read(x);
}
while (x < 10) {
    x = x + 1;
}
```

生成的四元式：

```text
('<',  'x', 5,    't1')
('JZ', 't1', None, 'L1')
('WRITE', 'x', None, None)
('JMP', None, None, 'L2')
('LABEL', 'L1', None, None)
('READ', None, None, 'x')
('LABEL', 'L2', None, None)
('LABEL', 'L3', None, None)
('<',  'x', 10,   't2')
('JZ', 't2', None, 'L4')
('+',  'x', 1,    't3')
('=',  't3', None, 'x')
('JMP', None, None, 'L3')
('LABEL', 'L4', None, None)
```

说明：比较运算先产生临时结果，再由 `JZ` 根据该结果跳转。

## 已确认的设计决定

1. **比较运算**：先算比较、`JZ` 根据结果跳转，不使用 `JLT` / `JGE` 等条件跳转 op。
2. **`=` 的方向**：`(源值, —, 目标变量)`。
3. **控制流字段位置**：`LABEL` 的标签在 `arg1`，`JMP` / `JZ` 的目标标签在 `result`。
4. **命名避让**：临时变量与标签的生成会跳过源码中已出现的标识符，避免覆盖用户变量。

后续若需调整，修改 `compiler/ir_generator.py` 中的 `_emit` 调用点，并同步更新本文与 `tests/test_ir.py`。
