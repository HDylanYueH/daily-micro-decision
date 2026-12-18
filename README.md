<div align="center">

[**中文**](README.md) · [**English**](README.en.md)

# daily-micro-decision · 每日微决策清单系统

**Turn a daily 3-5 item decision list into a one-tap ritual: reply `1A` / `2B`, the handler routes each choice by your agent-governance red lines.**<br>
**把"每天 3-5 条微决策卡片"变成一指回执仪式：回复 `1A`、`2B`，解析器按你的 AI 代理红线自动路由每条选择该由谁执行。**

[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)
[![Runtime](https://img.shields.io/badge/Runtime-Hermes%20Agent-blueviolet)](https://hermes-agent.nousresearch.com)
[![Language](https://img.shields.io/badge/Language-Python%203.11+-blue)]()
[![Dependencies](https://img.shields.io/badge/Dependencies-Zero-brightgreen)]()

> 决策清单每天 8 点推给你，你回 `1A/2B/N已完成`，AI 知道该做什么。<br>
> 付款、实盘、对外发布——红线动作永远只提醒，不代做。

[它解决什么](#它解决什么) · [快速上手](#快速上手) · [安装](#安装) · [目录](#目录)

</div>

---

## 它解决什么

| 痛点 | 解法 |
|---|---|
| 每天一堆小决策，回完消息就忘 | 卡片带编号，回执 `1A/2B/N已完成` 一行搞定 |
| AI 分不清哪些能自己做、哪些必须问 | 内置红线路由：付款/实盘/对外发布/关系维护 → 只提醒、起草、或推回审核，**永不代执行** |
| 回复怎么解析的？ | `reply.py --reply "1A"` 解析编号+选项，落日志、更新待办状态 |

支持的回执格式：`1A`、`2B`、`#1=A`、纯 `A`、`N已完成`（系统外完成，从 pending 移除）。

## 快速上手

```bash
python3 reply.py --reply "1A"      # 处理回执
python3 reply.py --scan            # 扫描待办动作
python3 reply.py --selftest        # 自检：分派/红线/解析回归（exit 0 = 通过）
```

配合 cron 的完整系统（建议）：

1. 每天 08:00 由 agent 生成 3-5 条决策卡片（编号 + 选项 + 红线标注）
2. 用户在任何聊天窗口回复 `1A/2B/...`
3. `reply.py` 解析回执 → 按红线路由 → 记录状态

状态文件：`~/.hermes/state/daily-micro-decision/`（自动创建）。

## 安装

```bash
git clone https://github.com/HDylanYueH/daily-micro-decision.git
cd daily-micro-decision
# Python 3.11+，纯标准库
```

### 依赖

- Python 3.11+
- 无第三方依赖

## 目录

```text
reply.py                    回执解析器（编号+选项 → 红线路由 → 状态落库 + 日志）
references/
  card-examples.md          卡片格式与回执示例（虚构内容，8 条覆盖 6 类主题）
```

## License

MIT © HDylanYueH
