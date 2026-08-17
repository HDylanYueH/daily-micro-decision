#!/usr/bin/env python3
"""Micro-decision reply handler.

Parses user replies from the chat gateway (Hermes inbound DM) and
translates them into card actions.

Usage:
  python micro-decision-reply.py --reply "1A"             # process reply
  python micro-decision-reply.py --reply "2B"             
  python micro-decision-reply.py --scan                   # scan for pending replies
  python micro-decision-reply.py --reply-file <path>      # process from file

Reply format accepted:
  NA / NB / NC  (e.g. "1A", "3C")           → card #N, option letter
  A / B / C     (e.g. just "A")             → most recent card
  #1 = A        (e.g. "#2 = B")             → verbose form
  N已完成 / N done / N finished / N 结项    → close card #N (remove from pending, never re-push)

IMPORTANT: an item done OUTSIDE the reply system (published, paid, decided)
is invisible to this state machine. Always close it with N已完成 or it
keeps re-pushing forever.
"""

from __future__ import annotations
import argparse, datetime, json, pathlib, re, sys
from typing import Optional

STATE_DIR = pathlib.Path.home() / ".hermes" / "state" / "daily-micro-decision"
CARDS_DIR = STATE_DIR
PENDING_FILE = STATE_DIR / "pending.json"
LAST_CARDS_FILE = STATE_DIR / "last-cards.json"
REPLY_LOG = STATE_DIR / "reply-log.jsonl"

REPLY_RX = re.compile(r'^\s*#?\s*(\d+)\s*[=\s]*\s*([ABCabc])\s*$')
SIMPLE_RX = re.compile(r'^\s*([ABCabc])\s*$')
DONE_RX = re.compile(r'^\s*#?\s*(\d+)\s*[=\s]*(?:已完成|完成|done|finished|结项|closed|发完|发好了)\s*$', re.IGNORECASE)


def core_title(t: str) -> str:
    """Strip red-state suffix after —— so card titles match pending items."""
    return t.split("——")[0].strip()


def today_str() -> str:
    return datetime.date.today().isoformat()


def load_today_cards() -> dict:
    """Parse today-YYYY-MM-DD.md and return {card_num: {title, category, option_a, option_b, option_c, ...}}."""
    path = CARDS_DIR / f"today-{today_str()}.md"
    if not path.exists():
        return {}
    
    text = path.read_text()
    cards = {}
    current = None
    in_card = False
    current_opts = {}
    
    for line in text.splitlines():
        # Match "### [#1] [🔋 求职] title" (new format with #N)
        m = re.match(r'^###\s+\[#(\d+)\]\s+\[([^\]]+)\]\s+(.+)', line)
        if m:
            if current is not None:
                cards[current] = current_opts
            current = int(m.group(1))
            category = m.group(2).strip()
            title = m.group(3).strip()
            current_opts = {"category": category, "title": title, "A": "", "B": "", "C": ""}
            in_card = True
            continue
        
        # Match "### [💰 投资] title" (old format without #N) — auto-assign N
        m = re.match(r'^###\s+\[([^\]]+)\]\s+(.+)', line)
        if m:
            if current is not None:
                cards[current] = current_opts
            current = len(cards) + 1  # auto-number
            category = m.group(1).strip()
            title = m.group(2).strip()
            current_opts = {"category": category, "title": title, "A": "", "B": "", "C": ""}
            in_card = True
            continue
        
        # Also match "### [#N] title" (numbered but no category emoji)
        
        # Match options: try inline format first (A·B·C on one line), then single-line fallback
        if in_card:
            has_separator = '·' in line
            if has_separator:
                # Inline format: "> **A. xxx** · **B. yyy** · **C. zzz**"
                for opt, next_opt in [('A', 'B'), ('B', 'C'), ('C', None)]:
                    if next_opt:
                        m3 = re.search(rf'\*\*{opt}\.\s*(.+?)\*\*\s*·', line)
                    else:
                        m3 = re.search(rf'\*\*{opt}\.\s*(.+?)\*\*', line)
                    if m3:
                        current_opts[opt] = m3.group(1).strip()
            else:
                # Single-line format: "> **A.** xxx" or "> A. xxx"
                for opt in ('A', 'B', 'C'):
                    m2 = re.match(rf'^[>]?\s*\**{opt}[\.\s\*]+\**\s*(.+)', line)
                    if m2:
                        current_opts[opt] = m2.group(1).strip()
    
    if current is not None:
        cards[current] = current_opts
    
    return cards


def load_pending() -> dict:
    try:
        return json.loads(PENDING_FILE.read_text()) if PENDING_FILE.exists() else {}
    except Exception:
        return {}


def save_pending(state: dict) -> None:
    PENDING_FILE.parent.mkdir(parents=True, exist_ok=True)
    PENDING_FILE.write_text(json.dumps(state, indent=2, ensure_ascii=False))


def log_reply(card_num: int, choice: str, action: str, result: str) -> None:
    REPLY_LOG.parent.mkdir(parents=True, exist_ok=True)
    entry = {
        "ts": datetime.datetime.now().isoformat(),
        "date": today_str(),
        "card_num": card_num,
        "choice": choice,
        "action": action,
        "result": result,
    }
    with REPLY_LOG.open("a") as f:
        f.write(json.dumps(entry, ensure_ascii=False) + "\n")


def determine_action(card: dict, choice: str) -> tuple[str, str]:
    """Return (action_type, description)."""
    category = card.get("category", "").lower()
    title = card.get("title", "")

    # === RED LINES: never auto-send/auto-pay/auto-contact ===
    RED_LINE_KEYWORDS = ["付款", "pay", "转账", "付费", "花", "元"]
    if any(kw in title or kw in card.get(choice, "") for kw in RED_LINE_KEYWORDS):
        return ("draft_only", f"红线：仅提醒，不代付。用户需亲自完成：{title}")

    if choice == "A":
        if any(kw in category for kw in ["求职", "关系"]):
            return ("draft_for_review", f"AI 起草 → 推回聊天给用户审核 → 用户点头才发")
        if "业务" in category:
            return ("checklist_or_draft", f"AI 起草检查清单/文档 → 用户审")
        if "内容" in category:
            return ("draft_for_review", f"AI 起草帖子/文章 → 用户审后自己发")
        if "学习" in category:
            return ("deliver_summary", f"AI 提炼摘要 → 推回聊天")
        if "投资" in category:
            return ("remind_only", f"红线：仅提醒，不含买卖建议。用户自己操作：{title}")
        if "日常" in category:
            return ("confirm_ack", f"确认收到 → 用户自己做：{title}")
        return ("draft_for_review", f"AI 起草 → 用户审")

    elif choice == "B":
        return ("confirm_ack", f"用户自己动手 → 已记入 gbrain take：{title}")

    else:  # C
        return ("skip_and_record", f"已跳过 → 写入 pending.json，本周不再推：{title}")


def process_reply(reply_text: str) -> str:
    """Process a single reply. Returns response message for the user."""
    cards = load_today_cards()
    if not cards:
        return "⚠️ 今天还没有微决策卡片。"

    m = DONE_RX.match(reply_text.strip())
    if m:
        card_num = int(m.group(1))
        choice = "DONE"
    else:
        m = REPLY_RX.match(reply_text.strip())
        if m:
            card_num = int(m.group(1))
            choice = m.group(2).upper()
        else:
            m = SIMPLE_RX.match(reply_text.strip())
            if m:
                choice = m.group(1).upper()
                card_num = max(cards.keys()) if cards else None
            else:
                return f"❓ 无法解析回复「{reply_text}」。请用格式：1A / 2B / 3C / 1已完成"

    if card_num is None or card_num not in cards:
        valid = ", ".join(str(n) for n in sorted(cards.keys()))
        return f"❓ 卡片 #{card_num} 不存在。今天的卡片编号：{valid}"

    card = cards[card_num]
    card_id = f"card-{today_str()}-{card_num}"
    pending = load_pending()

    if choice == "DONE":
        # Item completed outside the reply system (published/paid/decided) —
        # close it for good: remove from pending by title match, record closed.
        core = core_title(card["title"])
        pending_list = pending.get("pending", [])
        pending["pending"] = [p for p in pending_list
                              if core not in p.get("title", "") and p.get("title", "") not in core]
        pending.setdefault("closed", []).append({
            "id": card_id,
            "date": today_str(),
            "title": card["title"],
            "closed_via": "done_reply",
            "closed_at": datetime.datetime.now().isoformat(),
        })
        save_pending(pending)
        log_reply(card_num, "DONE", "close_item", "ok")
        return f"✅ 卡片 #{card_num} 已结项：{card['title']}\n🚫 不再推送。以后做完了直接回 N已完成 即可。"

    action_type, description = determine_action(card, choice)

    # Update pending state
    if choice == "C":
        # Mark as skipped
        pending.setdefault("skipped", []).append({
            "id": card_id,
            "date": today_str(),
            "title": card["title"],
            "category": card["category"],
        })
    else:
        # Mark as acked — remove matching pending item by core title
        # (was: `today_str() in first_seen`, which never matched red-flag
        # items whose first_seen is an older date → items re-pushed forever).
        core = core_title(card["title"])
        pending_list = pending.get("pending", [])
        pending["pending"] = [p for p in pending_list
                              if core not in p.get("title", "") and p.get("title", "") not in core]
        pending.setdefault("acked", []).append({
            "id": card_id,
            "date": today_str(),
            "choice": choice,
            "action": action_type,
        })
    
    save_pending(pending)
    log_reply(card_num, choice, action_type, "ok")

    # Build response
    response = (
        f"✅ 卡片 #{card_num}：你选了 **{choice}**\n"
        f"📋 {card['title']}\n"
        f"🔧 动作：{description}\n"
    )

    if action_type == "draft_for_review":
        response += "\n---\n✍️ AI 起草中…稍后推送给你审核。"
    elif action_type == "confirm_ack":
        response += "\n---\n✅ 已记录。"
    elif action_type == "skip_and_record":
        response += "\n---\n🚫 已跳过，本周不再推送。"

    return response


def main():
    parser = argparse.ArgumentParser(description="Micro-decision reply handler")
    parser.add_argument("--reply", type=str, help="Reply text to process (e.g., '1A', '2B')")
    parser.add_argument("--scan", action="store_true", help="Scan for pending actions (future)")
    args = parser.parse_args()

    if args.reply:
        result = process_reply(args.reply)
        print(result)
    elif args.scan:
        # Future: scan inbox for unprocessed replies
        print("scan mode: not yet implemented")
    else:
        parser.print_help()


if __name__ == "__main__":
    main()
