/* Opening 3장 — OpenCV 컴퓨터 비전 전처리 & 영상 스트림 실무 (learn_opencv) */
(function () {
  const { title, card, abbr, diagramCard, chainSvg, codeLinkPill } = UI;

  // 1. 표지
  DECK.slide({
    id: 'open-cover',
    part: 'opening',
    chap: '표지',
    theme: 'ink',
    dots: true,
    noChrome: true,
    title: 'OpenCV 컴퓨터 비전 전처리 & 영상 스트림 실무',
    notes: '전체 본편 표지입니다. 3 Parts · 7 Chapters · Pure-SVG 도식과 비교표, GitHub 바로가기 링크로 진행됩니다.',
    build(el, A) {
      const k = UI.box(el, 100, 120, 1720, 60, '', `<span class="chip" style="background:rgba(75,227,166,.18);color:#4BE3A6;font-size:20px;padding:10px 20px">Let's AX. · learn_opencv · 3 Parts · 7 Chapters</span>`);
      A(k, 'fade', 0, { dur: 0.35 });

      const h1 = UI.text(el, 'h1', `OpenCV 컴퓨터 비전 전처리 &amp;<br><span class="hl">영상 스트림 실무</span>`, 100, 220, 1720);
      h1.style.color = '#fff';
      A(h1, 'up', 0.08, { dur: 0.45 });

      const sub = UI.text(el, 'b1', `픽셀·이중 뷰어 · 기하/원근 · 명암/필터/컨투어 · 멀티스레드 비디오/MJPEG · 딥러닝 증강 파이프라인`, 100, 455, 1650);
      sub.style.color = '#C7D2E8';
      A(sub, 'up', 0.16, { dur: 0.42 });

      const flow = diagramCard(el, {
        x: 100, y: 600, w: 1720, h: 260, pad: 24,
        title: '전체 학습 파이프라인 한눈에 보기',
        badge: '7 Chapters',
        badgeBg: 'rgba(75,227,166,.18)',
        badgeFg: '#4BE3A6',
        boxH: 150,
        svg: chainSvg([
          { badge: 'CH.01', title: '기초 · 뷰어', sub: 'BGR / Headless', tone: 'blue' },
          { badge: 'CH.02', title: '기하 · ROI', sub: 'Affine / Homography', tone: 'blue' },
          { badge: 'CH.03', title: '명암 · HSV', sub: 'CLAHE / 마스킹', tone: 'amber' },
          { badge: 'CH.04', title: '필터 · 이진화', sub: 'Bilateral / Otsu', tone: 'amber' },
          { badge: 'CH.05', title: '엣지 · 컨투어', sub: 'Canny / 차영상', tone: 'amber' },
          { badge: 'CH.06', title: '비디오 · 스트림', sub: 'MOG2 / MJPEG', tone: 'violet' },
          { badge: 'CH.07', title: 'DL 전처리·증강', sub: 'Letterbox / BBox', tone: 'green' },
        ], { dark: true, boxH: 88, titleSize: 16.5, gap: 28, ariaLabel: '7개 챕터 전체 학습 파이프라인' }),
      });
      A(flow, 'up', 0.24, { dur: 0.44 });

      const foot = UI.text(el, 'b2', `화살표(→) 또는 Space 키로 이동 · O: 목차 · P: 발표자 창`, 100, 910, 1720);
      foot.style.color = '#8A96B4';
    },
  });

  // 2. 전체 커리큘럼 로드맵 (3 Parts · 7 Chapters)
  DECK.slide({
    id: 'open-roadmap',
    part: 'opening',
    chap: '전체 로드맵',
    theme: 'paper',
    title: 'Opening · 3 Parts · 7 Chapters 전체 학습 지도',
    notes: '각 챕터는 L1_intro(.py+.ipynb), L2_practice(.py), 그리고 Ch.06~07의 L3_advanced(.py) 단계로 확장됩니다.',
    build(el, A) {
      const T = title(el, 'OPENING · CURRICULUM ROADMAP', '3개 파트 · 7개 챕터 <span class="hl">전체 학습 지도</span>', { y: 48 });
      A(T.t, 'up', 0, { dur: 0.4 });

      const tbl = card(el, { x: 100, y: 205, w: 1720, h: 660, pad: 24 });
      tbl.innerHTML = `<div class="table-wrapper" tabindex="0" role="region" aria-label="전체 7챕터 로드맵">
        <table class="tbl tbl-sm">
          <thead><tr><th scope="col">Part</th><th scope="col">챕터</th><th scope="col">사용 이유 · 이전 한계 → 해결점</th><th scope="col">레벨 구성</th><th scope="col">바로가기</th></tr></thead>
          <tbody>
            <tr><th scope="row">Part 1</th><td><b>Ch.01</b> 기초·뷰어</td><td>로컬·CI 이중 뷰어 충돌과 BGR 반전·한글 깨짐 해결 (정적 단일각 한계 → Ch.02)</td><td>L1(5쌍) · L2(2)</td><td>${codeLinkPill('doc', '교안', 'docs/ch01_basics_and_viewer.md')} ${codeLinkPill('viz', 'viz', 'viz/ch01_basics_and_viewer.html')}</td></tr>
            <tr><th scope="row">Part 1</th><td><b>Ch.02</b> 기하·ROI</td><td>기울어진 계기판 4점 Homography 보정·JSON ROI (역광·저조도 한계 → Ch.03)</td><td>L1(5쌍) · L2(2)</td><td>${codeLinkPill('doc', '교안', 'docs/ch02_geometry_and_roi.md')} ${codeLinkPill('viz', 'viz', 'viz/ch02_geometry_and_roi.html')}</td></tr>
            <tr><th scope="row">Part 2</th><td><b>Ch.03</b> 명암·색공간</td><td>역광 라인 CLAHE 복원·HSV 마스킹으로 조도 한계 극복 (노이즈 잔존 → Ch.04)</td><td>L1(5쌍) · L2(2)</td><td>${codeLinkPill('doc', '교안', 'docs/ch03_color_and_histogram.md')} ${codeLinkPill('viz', 'viz', 'viz/ch03_color_and_histogram.html')}</td></tr>
            <tr><th scope="row">Part 2</th><td><b>Ch.04</b> 필터·이진화</td><td>Median/Bilateral 노이즈 제거·Adaptive 그림자 분리 (객체 계수 한계 → Ch.05)</td><td>L1(5쌍) · L2(2)</td><td>${codeLinkPill('doc', '교안', 'docs/ch04_filter_and_threshold.md')} ${codeLinkPill('viz', 'viz', 'viz/ch04_filter_and_threshold.html')}</td></tr>
            <tr><th scope="row">Part 2</th><td><b>Ch.05</b> 엣지·컨투어</td><td>모폴로지·컨투어·차영상 결함 탐지로 오탐 감소 (정지 영상 한계 → Ch.06)</td><td>L1(5쌍) · L2(2)</td><td>${codeLinkPill('doc', '교안', 'docs/ch05_edge_morph_contour.md')} ${codeLinkPill('viz', 'viz', 'viz/ch05_edge_morph_contour.html')}</td></tr>
            <tr><th scope="row">Part 3</th><td><b>Ch.06</b> 비디오·스트림</td><td>멀티스레드·MJPEG 관제·모션 녹화로 지연 해소 (클래스 인식 한계 → Ch.07)</td><td>L1(4쌍) · L2(2) · L3(1)</td><td>${codeLinkPill('doc', '교안', 'docs/ch06_video_and_streaming.md')} ${codeLinkPill('viz', 'viz', 'viz/ch06_video_and_streaming.html')}</td></tr>
            <tr><th scope="row">Part 3</th><td><b>Ch.07</b> 딥러닝·증강</td><td>YOLO Letterbox·AlbumentationsX BBox 동기 증강 (실촬영 도메인 갭 검수 연계)</td><td>L1(5쌍) · L2(2) · L3(1)</td><td>${codeLinkPill('doc', '교안', 'docs/ch07_dl_prep_and_augmentation.md')} ${codeLinkPill('viz', 'viz', 'viz/ch07_dl_prep_and_augmentation.html')}</td></tr>
          </tbody>
        </table>
      </div>`;
      A(tbl, 'up', 0.12, { dur: 0.42 });

      abbr(el, [['ROI', 'Region of Interest'], ['MOG2', 'Mixture of Gaussians v2'], ['MJPEG', 'Motion JPEG']]);
    },
  });

  // 3. 슬라이드 읽는 법 (4단 리듬)
  DECK.slide({
    id: 'open-how',
    part: 'opening',
    chap: '활용 가이드',
    theme: 'white',
    title: 'Opening · 매 챕터를 4장의 고정 리듬으로 익히는 법',
    notes: '모든 챕터는 개념 도식 → 핵심 비교표 → 시각화 대시보드 → GitHub 코드 내비게이션의 4장 리듬으로 구성됩니다.',
    build(el, A) {
      const T = title(el, 'OPENING · HOW TO READ', '모든 챕터는 <span class="hb">동일한 4장 리듬</span>으로 진행됩니다', { y: 50 });
      A(T.t, 'up', 0, { dur: 0.4 });

      const diag = diagramCard(el, {
        x: 100, y: 215, w: 1720, h: 300, pad: 24,
        title: '챕터별 4장 구성',
        badge: 'Concept → Compare → Viz → Code',
        badgeBg: '#D5F2E6',
        badgeFg: '#0B8A5F',
        boxH: 190,
        svg: chainSvg([
          { badge: '1/4', title: '핵심 개념 & SVG 도식', sub: '원리를 그림으로 직관 이해', tone: 'blue' },
          { badge: '2/4', title: '선택 기준 비교표', sub: '분기 다이어그램 + 장단점 표', tone: 'amber' },
          { badge: '3/4', title: '다크 시각화 대시보드', sub: 'KPI·흐름도·핵심 수치 확인', tone: 'teal' },
          { badge: '4/4', title: 'GitHub 코드 바로가기', sub: 'L1/L2/L3 링크 한곳에 정리', tone: 'green' },
        ], { boxH: 112, titleSize: 20, gap: 48, ariaLabel: '챕터 4장 고정 학습 리듬' }),
      });
      A(diag, 'up', 0.1, { dur: 0.42 });

      const tips = [
        ['초급자 추천', 'L1_intro (.ipynb + .py)를 위에서 아래로 먼저 실행하며 파라미터 변화를 눈으로 확인하세요.'],
        ['실무 전환', 'L2_practice (.py)는 shared 모듈을 재사용해 CLI/배치/웹 뷰어 형태로 확장한 코드입니다.'],
        ['심화 확장', 'Ch.06 모션 이벤트 레코더와 Ch.07 비디오→데이터셋 CLI는 L3_advanced에서 바로 확인합니다.'],
      ];
      tips.forEach(([k, v], i) => {
        const c = card(el, { x: 100 + i * 586, y: 560, w: 548, h: 270, pad: 28 });
        c.innerHTML = `<div class="h4" style="color:#0B8A5F;margin-bottom:12px">${k}</div><div class="b2" style="font-size:21.5px;line-height:1.58;color:#3A4766">${v}</div>`;
        A(c, 'up', 0.18 + i * 0.08, { dur: 0.4 });
      });
    },
  });
})();
