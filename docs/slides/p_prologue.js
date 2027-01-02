/* 프롤로그 4장 — OpenCV 컴퓨터 비전 전처리 & 영상 스트림 실무 (learn_opencv) */
DECK.part('prologue', 'Prologue · 입문 오리엔테이션', '#2F6BFF');

(function () {
  const { title, card, abbr, diagramCard, chainSvg, codeLinkPill } = UI;

  // 1. 강사 소개 & 과정 방향
  DECK.slide({
    id: 'pro-01',
    part: 'prologue',
    chap: '프롤로그 (1/4)',
    theme: 'ink',
    dots: true,
    title: '프롤로그 · OpenCV 컴퓨터 비전 전처리 & 영상 스트림 실무 소개',
    notes: '이 강의는 긴 코드나 연습문제 대신 직관적인 도식·비교표·GitHub 바로가기 링크로 OpenCV 핵심 전처리와 영상 스트림을 익히도록 설계되었습니다.',
    build(el, A) {
      const T = title(el, 'PROLOGUE · WELCOME', 'OpenCV 컴퓨터 비전 전처리 &amp; <span class="hl">영상 스트림 실무</span>', { y: 58 });
      A(T.t, 'up', 0, { dur: 0.42 });

      const prof = card(el, { x: 100, y: 220, w: 680, h: 610, pad: 32 });
      prof.style.background = 'rgba(255,255,255,.06)';
      prof.style.borderColor = 'rgba(255,255,255,.14)';
      prof.style.color = '#EEF1F8';
      prof.innerHTML = `
        <div class="row" style="gap:24px;align-items:center;margin-bottom:24px">
          <img src="assets/profile_ohsanghun.jpg" alt="오상훈 대표 프로필" style="width:118px;height:118px;border-radius:20px;object-fit:cover;border:2px solid rgba(75,227,166,.5)">
          <div>
            <div class="h3" style="color:#fff">오상훈 (Oh Sanghun)</div>
            <div class="b2" style="color:#9DBBFF;margin-top:6px">Let's AX. · AI/CV 실무 교육 설계</div>
          </div>
        </div>
        <div class="mini-card-grid" style="grid-template-columns:1fr;gap:14px">
          <div class="mini-card" style="background:rgba(255,255,255,.06);border-color:rgba(255,255,255,.14)"><strong style="color:#4BE3A6">강의 철학</strong><span style="color:#DCE3F5">긴 코드를 외우는 대신 다이어그램과 비교표로 원리를 이해하고, GitHub 링크로 즉시 실행합니다.</span></div>
          <div class="mini-card" style="background:rgba(255,255,255,.06);border-color:rgba(255,255,255,.14)"><strong style="color:#9DBBFF">이 저장소의 범위</strong><span style="color:#DCE3F5">3 Parts · 7 Chapters — 픽셀·뷰어 → 기하·ROI → 명암·필터·컨투어 → 비디오·MJPEG → 딥러닝 증강</span></div>
          <div class="mini-card" style="background:rgba(255,255,255,.06);border-color:rgba(255,255,255,.14)"><strong style="color:#FCD34D">실행 원칙</strong><span style="color:#DCE3F5">외부 다운로드 없이 <code>generate_synthetic_assets.py</code>로 모든 부품·계기판·영상을 즉시 재현합니다.</span></div>
        </div>`;
      A(prof, 'up', 0.12, { dur: 0.42 });

      const right = diagramCard(el, {
        x: 820, y: 220, w: 1000, h: 610, pad: 28,
        title: '프롤로그에서 확인하는 4가지',
        badge: '4 Slides',
        badgeBg: 'rgba(75,227,166,.2)',
        badgeFg: '#4BE3A6',
        boxH: 495,
        svg: UI.snakeGridSvg([
          { badge: '01', title: '과정 방향 & 강사', sub: '도식·표·GitHub 허브', tone: 'blue' },
          { badge: '02', title: '대표 장애 2가지', sub: 'GUI 충돌 · 입력 불량', tone: 'red' },
          { badge: '03', title: '4대 안전 원칙', sub: '환경 분리 · 무손실', tone: 'amber' },
          { badge: '04', title: '합성 샘플 자산', sub: '이미지 · 영상 · 라벨', tone: 'green' },
        ], { dark: true, cols: 2, ariaLabel: '프롤로그 4단계 구성' }),
      });
      A(right, 'up', 0.2, { dur: 0.42 });

      const links = UI.place(DECK.h('div', 'link-group', el), 100, 868, 1720);
      links.innerHTML = codeLinkPill('doc', '저장소 홈', '', true) + codeLinkPill('viz', '메인 강의 바로가기', 'lecture.html');
      abbr(el, [['OpenCV', 'Open Source Computer Vision Library'], ['CV', 'Computer Vision']]);
    },
  });

  // 2. 왜 전처리 & 뷰어 설계가 먼저일까? ([A] 키 정답 공개)
  DECK.slide({
    id: 'pro-02',
    part: 'prologue',
    chap: '프롤로그 (2/4)',
    theme: 'paper',
    title: '프롤로그 · 왜 전처리와 Head/Headless 뷰어 분리가 먼저일까?',
    notes: '초급자가 가장 먼저 겪는 두 가지 장애는 opencv-python / headless 혼재 충돌과 저품질 원본 투입입니다. [A] 키를 눌러 해결 전략을 공개하세요.',
    build(el, A) {
      const T = title(el, 'PROLOGUE · REAL-WORLD FAILURE', '모델보다 먼저 터지는 <span class="hr">OpenCV 2대 장애</span>', { y: 50 });
      A(T.t, 'up', 0, { dur: 0.4 });

      const c1 = card(el, { x: 100, y: 215, w: 840, h: 400, pad: 28 });
      c1.innerHTML = `
        <div class="h4" style="color:#B91C1C;margin-bottom:14px">장애 1 · 환경 충돌 (GUI 창이 안 뜨거나 크래시)</div>
        <div class="svg-diagram-wrap" style="height:210px">
          <svg viewBox="0 0 780 190" role="img" aria-label="opencv-python과 headless 혼재 설치 시 발생하는 충돌 도식">
            <rect x="16" y="34" width="230" height="120" rx="14" fill="#FEE2E2" stroke="#EF4444" stroke-width="2.2"/>
            <text x="131" y="78" text-anchor="middle" font-size="18" font-weight="800" fill="#991B1B">opencv-python</text>
            <text x="131" y="114" text-anchor="middle" font-size="14" fill="#7F1D1D">+ headless 동시 설치</text>
            <text x="278" y="102" text-anchor="middle" font-size="30" font-weight="800" fill="#EF4444">→</text>
            <rect x="308" y="34" width="210" height="120" rx="14" fill="#FEF2F2" stroke="#DC2626" stroke-width="2.2"/>
            <text x="413" y="78" text-anchor="middle" font-size="18" font-weight="800" fill="#991B1B">cv2.imshow()</text>
            <text x="413" y="114" text-anchor="middle" font-size="14" fill="#7F1D1D">GTK/Qt 백엔드 오류</text>
            <text x="550" y="102" text-anchor="middle" font-size="30" font-weight="800" fill="#EF4444">→</text>
            <rect x="580" y="34" width="184" height="120" rx="14" fill="#1E293B" stroke="#64748B" stroke-width="2.2"/>
            <text x="672" y="78" text-anchor="middle" font-size="18" font-weight="800" fill="#FCA5A5">CI / Docker</text>
            <text x="672" y="114" text-anchor="middle" font-size="14" fill="#E2E8F0">실행 즉시 중단</text>
          </svg>
        </div>
        <div class="b2" style="margin-top:12px;font-size:20px;color:#3A4766">로컬 창 표시(<code>head</code>)와 서버/CI(<code>headless</code>) 패키지를 한 환경에 섞어 설치하면 import 순서에 따라 GUI가 깨집니다.</div>`;
      A(c1, 'up', 0.1, { dur: 0.4 });

      const c2 = card(el, { x: 980, y: 215, w: 840, h: 400, pad: 28 });
      c2.innerHTML = `
        <div class="h4" style="color:#9A5B00;margin-bottom:14px">장애 2 · 저품질 입력 (Garbage In, Garbage Out)</div>
        <div class="svg-diagram-wrap" style="height:210px">
          <svg viewBox="0 0 780 190" role="img" aria-label="저조도 기울어진 노이즈 이미지가 오탐과 미검출을 유발하는 도식">
            <rect x="16" y="34" width="230" height="120" rx="14" fill="#FEF3C7" stroke="#F59E0B" stroke-width="2.2"/>
            <text x="131" y="78" text-anchor="middle" font-size="18" font-weight="800" fill="#92400E">역광 · 기울어짐</text>
            <text x="131" y="114" text-anchor="middle" font-size="14" fill="#78350F">소금후추 노이즈 혼재</text>
            <text x="278" y="102" text-anchor="middle" font-size="30" font-weight="800" fill="#D97706">→</text>
            <rect x="308" y="34" width="210" height="120" rx="14" fill="#FFEDD5" stroke="#EA580C" stroke-width="2.2"/>
            <text x="413" y="78" text-anchor="middle" font-size="18" font-weight="800" fill="#9A3412">단순 임계값</text>
            <text x="413" y="114" text-anchor="middle" font-size="14" fill="#7C2D12">윤곽선 단절 · 배경 오염</text>
            <text x="550" y="102" text-anchor="middle" font-size="30" font-weight="800" fill="#EA580C">→</text>
            <rect x="580" y="34" width="184" height="120" rx="14" fill="#1E293B" stroke="#64748B" stroke-width="2.2"/>
            <text x="672" y="78" text-anchor="middle" font-size="18" font-weight="800" fill="#FCD34D">AI 모델</text>
            <text x="672" y="114" text-anchor="middle" font-size="14" fill="#E2E8F0">오탐 · 미검출 폭증</text>
          </svg>
        </div>
        <div class="b2" style="margin-top:12px;font-size:20px;color:#3A4766">모델을 더 크게 만들기 전에 CLAHE·Homography·Adaptive Threshold·Letterbox 같은 기본 전처리가 먼저 필요합니다.</div>`;
      A(c2, 'up', 0.18, { dur: 0.4 });

      const reveal = UI.box(el, 100, 650, 1720, 210, 'prob-reveal');
      reveal.setAttribute('data-revealed', 'false');
      reveal.setAttribute('role', 'button');
      reveal.setAttribute('tabindex', '0');
      reveal.setAttribute('aria-pressed', 'false');
      reveal.innerHTML = `<div class="prob-q">질문: 두 장애를 코드 수정 없이 재현·차단하는 이 저장소의 핵심 해법은? (<code>[A]</code> 키 또는 클릭으로 공개)</div>
        <div class="prob-a">해법: <b>(1) <code>VIEW_MODE=auto|head|headless</code> 어댑터</b>와 분리 Docker 프로필로 GUI 충돌을 원천 차단하고, <b>(2) Ch.01~07 표준 전처리 파이프라인</b>으로 조명·원근·노이즈·좌표 불일치를 단계별로 제거합니다.</div>`;
      reveal.addEventListener('click', () => {
        const next = reveal.getAttribute('data-revealed') !== 'true';
        reveal.setAttribute('data-revealed', String(next));
        reveal.setAttribute('aria-pressed', String(next));
      });
      A(reveal, 'up', 0.26, { dur: 0.4 });

      abbr(el, [['CLAHE', 'Contrast Limited Adaptive Histogram Equalization'], ['CI', 'Continuous Integration']]);
    },
  });

  // 3. 4대 안전 원칙
  DECK.slide({
    id: 'pro-03',
    part: 'prologue',
    chap: '프롤로그 (3/4)',
    theme: 'white',
    title: '프롤로그 · 초급자를 위한 OpenCV 실무 4대 안전 원칙',
    notes: '원본 불변성, 채널/좌표 명시, 환경 분리, 리소스 해제라는 4가지 습관만으로 실무 버그 대부분을 예방할 수 있습니다.',
    build(el, A) {
      const T = title(el, 'PROLOGUE · SAFETY PRINCIPLES', '현업 버그를 막는 <span class="hb">4대 안전 원칙</span>', { y: 52 });
      A(T.t, 'up', 0, { dur: 0.4 });

      const items = [
        ['원칙 01', '원본 불변성 & 무손실 저장', '원본 이미지는 덮어쓰지 않고 <code>outputs/</code>에 PNG로 저장합니다. JPEG 반복 저장은 미세 결함을 지웁니다.', '#2F6BFF', '#DCE6FF'],
        ['원칙 02', '채널 순서 & 자료형 명시', 'OpenCV는 <code>BGR</code>·<code>uint8</code>, Matplotlib/PyTorch는 <code>RGB</code>·<code>float32</code>임을 항상 확인하고 오버플로(<code>clip</code>)를 방지합니다.', '#0B8A5F', '#D5F2E6'],
        ['원칙 03', 'Head / Headless 환경 분리', '<code>opencv-python</code>과 <code>opencv-python-headless</code>를 섞어 설치하지 않고 <code>shared.viewer</code>로 출력 방식을 전환합니다.', '#9A5B00', '#FDEFD3'],
        ['원칙 04', '리소스 자동 해제 & BBox 동기화', '비디오 스트림은 <code>open_video_capture()</code>로 반드시 <code>release()</code>하고, 기하 증강 시 라벨 박스도 함께 변환합니다.', '#5B3FD6', '#E6E0FF'],
      ];
      items.forEach(([num, head, desc, fg, bg], i) => {
        const x = i % 2 === 0 ? 100 : 980;
        const y = i < 2 ? 225 : 535;
        const c = card(el, { x, y, w: 840, h: 270, pad: 30 });
        c.innerHTML = `<span class="chip" style="background:${bg};color:${fg};margin-bottom:14px">${num}</span>
          <div class="h3" style="margin-bottom:10px">${head}</div>
          <div class="b2" style="font-size:21.5px;line-height:1.55;color:#3A4766">${desc}</div>`;
        A(c, 'up', 0.1 + i * 0.08, { dur: 0.4 });
      });

      const kc = DECK.h('div', 'key-callout', el, `<span class="kc-badge">핵심 요약</span><span>이 4가지 원칙은 <b><code>shared/</code> 공통 모듈</b>과 <b><code>tests/test_dod.py</code></b>에 그대로 녹아 있습니다.</span>`);
      A(kc, 'up', 0.45, { dur: 0.38 });
    },
  });

  // 4. 합성 샘플 자산 구조
  DECK.slide({
    id: 'pro-04',
    part: 'prologue',
    chap: '프롤로그 (4/4)',
    theme: 'paper',
    title: '프롤로그 · 외부 파일 없이 실행하는 합성 샘플 자산',
    notes: 'data/generate_synthetic_assets.py가 생성하는 모든 이미지·동영상·라벨 자산을 한눈에 확인하고 메인 강의로 넘어갑니다.',
    build(el, A) {
      const T = title(el, 'PROLOGUE · SYNTHETIC ASSETS', '외부 다운로드 없는 <span class="hl">합성 샘플 자산 구조</span>', { y: 48 });
      A(T.t, 'up', 0, { dur: 0.4 });

      const top = diagramCard(el, {
        x: 100, y: 195, w: 1720, h: 196, pad: 16,
        boxH: 162,
        svg: chainSvg([
          { badge: 'GEN', title: 'generate_synthetic_assets.py', sub: '시드 고정 재현 생성', tone: 'blue' },
          { badge: 'IMG', title: '부품·계기판·노이즈 PNG', sub: '7종 + batch_parts(4장)', tone: 'teal' },
          { badge: 'VID', title: 'conveyor_3s.mp4', sub: '15fps × 3초 = 45프레임', tone: 'amber' },
          { badge: 'ANN', title: 'COCO JSON · YOLO TXT', sub: 'EDA 결함 포함 라벨', tone: 'violet' },
        ], { boxH: 86, titleSize: 19.5, gap: 48, ariaLabel: '합성 샘플 자산 생성 흐름' }),
      });
      A(top, 'up', 0.08, { dur: 0.38 });

      const tbl = card(el, { x: 100, y: 412, w: 1720, h: 455, pad: 24 });
      tbl.innerHTML = `<div class="row" style="justify-content:space-between;align-items:center;margin-bottom:12px">
          <div class="h4">data/samples/ 주요 파일 및 사용 챕터</div>
          <div class="link-group">${codeLinkPill('py', 'generate_synthetic_assets.py', 'data/generate_synthetic_assets.py')}${codeLinkPill('doc', 'data/README.md', 'data/README.md')}${codeLinkPill('viz', '메인 강의 시작 →', 'lecture.html')}</div>
        </div>
        <div class="table-wrapper" tabindex="0" role="region" aria-label="합성 샘플 자산 표">
          <table class="tbl tbl-sm">
            <thead><tr><th scope="col">파일명</th><th scope="col">특징 / 의도된 결함</th><th scope="col">주요 사용 챕터</th></tr></thead>
            <tbody>
              <tr><th scope="row"><code>lowlight_backlit_part.png</code></th><td>좌측 암부·우상단 역광·4색 마커·스크래치</td><td>Ch.01, Ch.03</td></tr>
              <tr><th scope="row"><code>tilted_panel.png</code> + JSON</th><td>기울어진 사각형 계기판과 4개 코너 좌표</td><td>Ch.02</td></tr>
              <tr><th scope="row"><code>noisy_part.png</code></th><td>가우시안 + 소금후추 노이즈 혼합 부품</td><td>Ch.04</td></tr>
              <tr><th scope="row"><code>reference_clean</code> / <code>defective_part.png</code></th><td>정상 기준 대비 스크래치·찍힘 차영상 비교</td><td>Ch.05</td></tr>
              <tr><th scope="row"><code>conveyor_3s.mp4</code></th><td>이동 객체가 포함된 3초 컨베이어 합성 영상</td><td>Ch.06, Ch.07</td></tr>
              <tr><th scope="row"><code>annotations/</code></th><td>COCO JSON(결함 라벨 포함), YOLO TXT, <code>data.yaml</code></td><td>Ch.07</td></tr>
            </tbody>
          </table>
        </div>`;
      A(tbl, 'up', 0.16, { dur: 0.42 });
    },
  });
})();
