#!/bin/bash
# 자율 세션 라이브 대시보드 — 2초마다 갱신
cd /home/karma/Everything_About_PLA
export PYTHONIOENCODING=utf-8
while true; do
  clear
  echo "══════════ Everything_About_PLA 자율 세션 라이브 ($(date '+%H:%M:%S')) ══════════"
  echo ""
  echo "── 최근 커밋(배치) ──────────────────────────────────────────"
  git log --oneline -5 2>/dev/null
  echo ""
  L=$(ls -t /tmp/claude-1000/-home-karma/b8585855-9356-4c0d-bd1f-d2b64497994a/scratchpad/rg*.txt 2>/dev/null | head -1)
  echo "── 진행 중 백그라운드 (regen: $(pgrep -f regen.py | wc -l)개 · 최신 로그: ${L##*/}) ──"
  [ -n "$L" ] && tail -6 "$L"
  echo ""
  W=$(ls -td /home/karma/.claude/projects/-home-karma/b8585855-9356-4c0d-bd1f-d2b64497994a/subagents/workflows/wf_* 2>/dev/null | head -1)
  if [ -n "$W" ]; then
    NA=$(ls "$W"/agent-*.jsonl 2>/dev/null | wc -l)
    ND=$(grep -c '"type":"result"' "$W/journal.jsonl" 2>/dev/null || echo 0)
    echo "── 멀티에이전트 워크플로 (최신: ${W##*/}) ──"
    echo "  에이전트 ${NA}명 기동 · 완료 ${ND}명  (상세: Claude Code 에서 /workflows)"
    echo ""
  fi
  echo "── .autopilot.log 꼬리 ──────────────────────────────────────"
  tail -4 .autopilot.log 2>/dev/null
  echo ""
  echo "── 락 상태 ──"
  if [ -f .autopilot.lock ]; then echo "🔒 배치 진행 중 ($(( $(date +%s) - $(stat -c %Y .autopilot.lock) ))초 경과)"; else echo "🔓 대기 (다음 크론/작업 대기)"; fi
  sleep 2
done
