# FlowSite 2.0 홍보 사이트 (원장 대상)

클라우드호스피탈 플로우사이트 단독 홍보 랜딩페이지 + 매일 발행 인사이트. 정적 사이트.

- 배포 파일: `public/` (Cloudflare Workers Static Assets, `main` 푸시 시 자동 배포)
- 인사이트 원문: `content/posts/*.md` → `python3 scripts/build.py` → `public/insights/`, 홈 최신글 3개, `llms.txt`, `sitemap.xml`
- 발행 계획: `content/calendar.md` (30일) · SNS 재가공본: `content/social/`
- 도메인 확정 시: `site.json`의 `url`에 `https://도메인` 입력 후 빌드 → canonical·og:url·sitemap 자동 생성
- 수치 출처: 2026 KR Package 제안서(가격·클릭 목표), 「Code Red, Golden Hour」(2026), Similarweb(2026.9), 메디게이트 의사 1,380명 조사
