/* Part 3 (9 Slides) — Ch.06 비디오·스트리밍 & Ch.07 딥러닝 전처리·증강 */
(function () {
  const { title, card, abbr, diagramCard, partDividerSlide, vizLayout, codeNavSlide, chainSvg } = UI;

  DECK.slide({
    id: 'p3-intro',
    part: 'p3',
    chap: 'Part 3 인트로',
    theme: 'ink',
    dots: true,
    title: 'Part 3 · 비디오 스트림 & 딥러닝 증강 (Ch.06~07)',
    notes: 'Part 3에서는 정지 이미지를 넘어 실시간 비디오/MJPEG 스트림 처리와 PyTorch·YOLO·AlbumentationsX 기반 딥러닝 전처리 파이프라인으로 연결합니다.',
    build(el, A) {
      partDividerSlide(el, A, {
        kicker: 'PART 3 · CH.06 ~ CH.07',
        heading: '비디오 스트리밍 &amp; <span class="hl">딥러닝 전처리·증강</span>',
        badge: '2 Chapters · 9 Slides',
        badgeBg: 'rgba(124,92,255,.24)',
        badgeFg: '#C4B5FD',
        diagramTitle: 'Part 3 처리 흐름',
        steps: [
          { badge: '01', title: 'VideoCapture', sub: '코덱 · FPS 샘플링', tone: 'violet' },
          { badge: '02', title: 'MOG2 배경 차분', sub: '이동 객체 모션 감지', tone: 'blue' },
          { badge: '03', title: '멀티스레드·MJPEG', sub: 'FastAPI 웹 스트림', tone: 'teal' },
          { badge: '04', title: 'HWC→CHW · Letterbox', sub: '비율 유지 텐서 변환', tone: 'amber' },
          { badge: '05', title: 'COCO ↔ YOLO', sub: '포맷 변환 · EDA 검증', tone: 'slate' },
          { badge: '06', title: 'BBox 동기화 증강', sub: 'AlbumentationsX · CLI', tone: 'green' },
        ],
        tableTitle: 'Part 3 포함 챕터 (L3 확장 포함)',
        rows: [
          ['Ch.06', '비디오·스트림', 'MOG2, 멀티스레드 리더, MJPEG 뷰어, 모션 이벤트 레코더', 'chapters/ch06_video_and_streaming'],
          ['Ch.07', '딥러닝·증강', 'Letterbox, COCO↔YOLO, AlbumentationsX, 비디오→데이터셋 CLI', 'chapters/ch07_dl_prep_and_augmentation'],
        ],
        highlights: [
          ['L3 심화 확장', 'Ch.06 모션 이벤트 레코더와 Ch.07 비디오→데이터셋 CLI까지 실전 파이프라인 완성'],
          ['서버 시각화', 'Headless 환경에서는 imshow() 대신 FastAPI MJPEG 스트림으로 브라우저에서 실시간 확인'],
        ],
        callout: '실시간 영상 지연을 없애고, 추출한 프레임을 딥러닝 검출 모델 학습 데이터로 어떻게 연결할까?',
        abbr: [['FPS', 'Frames Per Second'], ['MOG2', 'Mixture of Gaussians v2'], ['BBox', 'Bounding Box']],
      });
    },
  });

  // =========================================================================
  // Ch.06: 비디오 I/O, MOG2 & MJPEG 스트리밍 (4 Slides)
  // =========================================================================
  DECK.slide({
    id: 'ch06-concept',
    part: 'p3',
    chap: 'Ch.06 개념 & 도식 (1/4)',
    theme: 'white',
    title: 'Ch.06 · 멀티스레드 프레임 리더 & Headless MJPEG 웹 뷰어',
    notes: '단일 루프 동기 읽기에서는 추론 시간이 길어질수록 오래된 프레임이 쌓입니다. 별도 리더 스레드와 MJPEG 웹 스트림 구조를 설명합니다.',
    build(el, A) {
      const T = title(el, 'PART 3 · CH.06 VIDEO & STREAMING', '프레임 지연 없는 <span class="hb">멀티스레드</span> &amp; <span class="hl">MJPEG 스트리밍</span>', { y: 48 });
      A(T.t, 'up', 0, { dur: 0.4 });

      const diag = diagramCard(el, {
        x: 100, y: 205, w: 1720, h: 255, pad: 22,
        title: 'Headless 실시간 영상 파이프라인 구조',
        badge: 'L2 · L3 Architecture',
        badgeBg: '#E6E0FF',
        badgeFg: '#5B3FD6',
        boxH: 155,
        svg: chainSvg([
          { badge: 'SRC', title: 'conveyor_3s.mp4 / RTSP', sub: 'open_video_capture()', tone: 'slate' },
          { badge: 'THREAD', title: '멀티스레드 리더', sub: '최신 프레임 1장 유지', tone: 'blue' },
          { badge: 'DETECT', title: 'MOG2 배경 차분', sub: '움직임 마스크 · 면적', tone: 'amber' },
          { badge: 'ENCODE', title: 'JPEG 인코딩', sub: 'imencode(".jpg")', tone: 'teal' },
          { badge: 'VIEW/REC', title: 'FastAPI MJPEG / 레코더', sub: '브라우저 확인 · 이벤트 저장', tone: 'green' },
        ], { boxH: 94, titleSize: 18, gap: 38, ariaLabel: 'Headless 멀티스레드 MJPEG 스트리밍 파이프라인' }),
      });
      A(diag, 'up', 0.1, { dur: 0.42 });

      const cards = [
        ['1. 리소스 자동 해제', '<code>shared/video_io.py</code>의 <code>open_video_capture()</code> 컨텍스트 매니저로 예외 시에도 반드시 <code>release()</code>합니다.'],
        ['2. FPS · 키프레임 샘플링', '모든 프레임을 처리하지 않고 목표 간격(예: 1초당 2프레임)만 추출해 연산량과 중복 데이터를 줄입니다.'],
        ['3. 모션 이벤트 레코더 (L3)', 'MOG2 움직임 면적이 임계값을 넘을 때만 클립과 타임스탬프 JSON을 저장해 저장 공간을 절약합니다.'],
      ];
      cards.forEach(([h, d], i) => {
        const c = card(el, { x: 100 + i * 586, y: 495, w: 548, h: 325, pad: 28 });
        c.innerHTML = `<div class="h4" style="color:#5B3FD6;margin-bottom:12px">${h}</div><div class="b2" style="font-size:21px;line-height:1.58;color:#3A4766">${d}</div>`;
        A(c, 'up', 0.18 + i * 0.08, { dur: 0.4 });
      });
    },
  });

  DECK.slide({
    id: 'ch06-table',
    part: 'p3',
    chap: 'Ch.06 비교표 (2/4)',
    theme: 'paper',
    title: 'Ch.06 · 비디오 코덱 & 읽기 루프(단일 vs 멀티스레드) 비교',
    notes: '코덱 호환성, 동기 vs 비동기 읽기 루프, Head vs Headless 출력 차이를 비교합니다.',
    build(el, A) {
      const T = title(el, 'PART 3 · CH.06 STREAMING COMPARISON', '동기 루프 vs <span class="hl">멀티스레드</span> &amp; 코덱 비교', { y: 46 });
      A(T.t, 'up', 0, { dur: 0.4 });

      const c1 = card(el, { x: 100, y: 205, w: 1720, h: 315, pad: 24 });
      c1.innerHTML = `<div class="h4" style="margin-bottom:10px">비디오 읽기 구조 비교</div>
        <div class="table-wrapper" tabindex="0" role="region" aria-label="비디오 읽기 구조 비교표">
          <table class="tbl tbl-sm">
            <thead><tr><th scope="col">구조</th><th scope="col">프레임 버퍼링</th><th scope="col">지연(Latency)</th><th scope="col">권장 환경</th></tr></thead>
            <tbody>
              <tr><th scope="row">단일 스레드 <code>cap.read()</code></th><td>내부 큐 누적 가능</td><td>처리 느리면 지연 증가</td><td>오프라인 MP4 배치 분석</td></tr>
              <tr><th scope="row">멀티스레드 리더 (L2_01)</th><td>항상 최신 프레임 교체</td><td><b>낮음 (실시간 유지)</b></td><td>웹캠 · RTSP 실시간 추론</td></tr>
            </tbody>
          </table>
        </div>`;
      A(c1, 'up', 0.1, { dur: 0.4 });

      const c2 = card(el, { x: 100, y: 550, w: 1720, h: 310, pad: 24 });
      c2.innerHTML = `<div class="h4" style="margin-bottom:10px">주요 코덱 및 Head/Headless 재생 루프</div>
        <div class="table-wrapper" tabindex="0" role="region" aria-label="코덱 및 재생 루프 비교">
          <table class="tbl tbl-sm">
            <thead><tr><th scope="col">항목</th><th scope="col">특징</th><th scope="col">주의점</th></tr></thead>
            <tbody>
              <tr><th scope="row"><code>mp4v</code> (MP4)</th><td>OpenCV 기본 환경에서 광범위 호환</td><td>일부 브라우저 직접 재생 제한 가능</td></tr>
              <tr><th scope="row"><code>MJPG</code> (AVI)</th><td>프레임 독립 압축, 빠른 인코딩</td><td>파일 용량이 상대적으로 큼</td></tr>
              <tr><th scope="row">Headless 루프 / MJPEG</th><td>CI·Docker에서 안전, 웹 브라우저 실시간 확인</td><td>연결 종료 시 스트림 제너레이터 정리 필수</td></tr>
            </tbody>
          </table>
        </div>`;
      A(c2, 'up', 0.18, { dur: 0.4 });
    },
  });

  DECK.slide({
    id: 'ch06-viz',
    part: 'p3',
    chap: 'Ch.06 시각화 (3/4)',
    theme: 'white',
    title: 'Ch.06 · 시각화 대시보드 (비디오 & 스트리밍)',
    notes: 'Ch.06 시각화 대시보드 링크입니다.',
    build(el, A) {
      vizLayout(el, A, {
        kicker: 'PART 3 · CH.06 VISUAL DASHBOARD',
        heading: 'Ch.06 <span class="hb">비디오 &amp; 스트리밍</span> 시각화 대시보드',
        href: 'viz/ch06_video_and_streaming.html',
        iframeTitle: 'Ch.06 비디오와 스트리밍 시각화 대시보드',
        leftTitle: '관찰 포인트',
        bullets: [
          '<b>conveyor_3s.mp4</b>는 15fps × 3초 = 총 45프레임 합성 영상입니다.',
          '<b>MOG2</b>로 배경 모델을 학습하면 조명 변화가 적은 환경에서 이동 객체만 분리됩니다.',
          '<b>FastAPI MJPEG</b>는 <code>multipart/x-mixed-replace</code> 헤더로 브라우저에 스트림을 전송합니다.',
        ],
        links: [['doc', 'Ch.06 교안', 'docs/ch06_video_and_streaming.md']],
      });
    },
  });

  DECK.slide({
    id: 'ch06-code',
    part: 'p3',
    chap: 'Ch.06 코드 허브 (4/4)',
    theme: 'paper',
    title: 'Ch.06 · GitHub 실습 코드 & 노트북 바로가기',
    notes: 'Ch.06 L1_intro 4쌍, L2_practice 2개, L3_advanced 1개 파일 링크를 제공합니다.',
    build(el, A) {
      codeNavSlide(el, A, {
        kicker: 'PART 3 · CH.06 CODE HUB',
        heading: 'Ch.06 비디오·스트림 <span class="hl">GitHub 코드 바로가기</span>',
        docPath: 'docs/ch06_video_and_streaming.md',
        readmePath: 'chapters/ch06_video_and_streaming/README.md',
        vizHref: 'viz/ch06_video_and_streaming.html',
        flowSteps: [
          { badge: 'L1-01~02', title: '코덱·FPS 샘플링', tone: 'violet' },
          { badge: 'L1-03', title: 'MOG2 배경 차분', tone: 'blue' },
          { badge: 'L1-04', title: 'Head/Headless 루프', tone: 'teal' },
          { badge: 'L2-01~02', title: '멀티스레드·MJPEG', tone: 'amber' },
          { badge: 'L3-03', title: '이벤트 레코더', tone: 'green' },
        ],
        files: [
          { level: 'L1_intro', title: 'L1_01_video_read_write_codec', desc: 'VideoCapture 메타 확인 및 VideoWriter 코덱 저장', output: 'output.mp4', links: [['ipynb', '.ipynb', 'chapters/ch06_video_and_streaming/L1_intro/L1_01_video_read_write_codec.ipynb'], ['py', '.py', 'chapters/ch06_video_and_streaming/L1_intro/L1_01_video_read_write_codec.py']] },
          { level: 'L1_intro', title: 'L1_02_fps_keyframe_sampling', desc: '목표 FPS 간격 기반 키프레임 추출', output: 'keyframes/*.png', links: [['ipynb', '.ipynb', 'chapters/ch06_video_and_streaming/L1_intro/L1_02_fps_keyframe_sampling.ipynb'], ['py', '.py', 'chapters/ch06_video_and_streaming/L1_intro/L1_02_fps_keyframe_sampling.py']] },
          { level: 'L1_intro', title: 'L1_03_bg_subtraction_mog2', desc: 'MOG2 배경 모델로 이동 객체 마스크 추출', output: 'mog2 PNG', links: [['ipynb', '.ipynb', 'chapters/ch06_video_and_streaming/L1_intro/L1_03_bg_subtraction_mog2.ipynb'], ['py', '.py', 'chapters/ch06_video_and_streaming/L1_intro/L1_03_bg_subtraction_mog2.py']] },
          { level: 'L1_intro', title: 'L1_04_video_head_vs_headless_loop', desc: 'GUI 창 재생 vs Headless 배치 처리 루프 비교', output: 'summary.json', links: [['ipynb', '.ipynb', 'chapters/ch06_video_and_streaming/L1_intro/L1_04_video_head_vs_headless_loop.ipynb'], ['py', '.py', 'chapters/ch06_video_and_streaming/L1_intro/L1_04_video_head_vs_headless_loop.py']] },
          { level: 'L2_practice', title: 'L2_01_multithread_stream_reader', desc: '별도 리더 스레드로 최신 프레임 유지·FPS 계측', output: 'reader_stats.json', links: [['py', '.py', 'chapters/ch06_video_and_streaming/L2_practice/L2_01_multithread_stream_reader.py']] },
          { level: 'L2_practice', title: 'L2_02_headless_mjpeg_web_viewer', desc: 'FastAPI 기반 Headless MJPEG 웹 스트리밍 뷰어', output: '/video_feed', links: [['py', '.py', 'chapters/ch06_video_and_streaming/L2_practice/L2_02_headless_mjpeg_web_viewer.py']] },
          { level: 'L3_advanced', title: 'L3_03_motion_event_recorder', desc: '모션 감지 임계치 초과 시 자동 클립·이벤트 저장', output: 'events/*.mp4·json', links: [['py', '.py', 'chapters/ch06_video_and_streaming/L3_advanced/L3_03_motion_event_recorder.py']] },
        ],
      });
    },
  });

  // =========================================================================
  // Ch.07: 딥러닝 전처리 & AlbumentationsX BBox 증강 (4 Slides)
  // =========================================================================
  DECK.slide({
    id: 'ch07-concept',
    part: 'p3',
    chap: 'Ch.07 개념 & 도식 (1/4)',
    theme: 'white',
    title: 'Ch.07 · HWC→CHW 정규화, Letterbox & BBox 동기화 증강',
    notes: 'OpenCV 이미지를 딥러닝 모델 입력으로 바꿀 때 발생하는 3대 실수(채널 순서, 비율 찌그러짐, BBox 미동기화)를 그림으로 정리합니다.',
    build(el, A) {
      const T = title(el, 'PART 3 · CH.07 DL PREP & AUGMENTATION', '텐서 변환 · <span class="hb">Letterbox</span> &amp; <span class="hl">BBox 동기화 증강</span>', { y: 48 });
      A(T.t, 'up', 0, { dur: 0.4 });

      const svgCard = card(el, { x: 100, y: 205, w: 1020, h: 615, pad: 24 });
      svgCard.innerHTML = `<div class="h4" style="margin-bottom:10px">OpenCV(BGR·HWC) → PyTorch(RGB·CHW) &amp; Letterbox</div>
        <div class="svg-diagram-wrap" style="height:520px">
          <svg viewBox="0 0 940 440" role="img" aria-label="HWC에서 CHW 정규화 텐서 변환과 비율 유지 Letterbox 패딩 도식">
            <rect x="20" y="24" width="430" height="390" rx="18" fill="#F8FAFC" stroke="#CBD5E1" stroke-width="2"/>
            <text x="235" y="58" text-anchor="middle" font-size="19" font-weight="800" fill="#0F1B3D">1. 텐서 변환 (4단계)</text>
            <rect x="52" y="92" width="366" height="58" rx="10" fill="#DBEAFE" stroke="#2563EB" stroke-width="2"/>
            <text x="235" y="127" text-anchor="middle" font-size="15.5" font-weight="700" fill="#1E3A8A">BGR → RGB (채널 순서 교정)</text>
            <rect x="52" y="168" width="366" height="58" rx="10" fill="#FEF3C7" stroke="#D97706" stroke-width="2"/>
            <text x="235" y="203" text-anchor="middle" font-size="15.5" font-weight="700" fill="#92400E">uint8(0~255) → float32(0~1) 정규화</text>
            <rect x="52" y="244" width="366" height="58" rx="10" fill="#EDE9FE" stroke="#7C3AED" stroke-width="2"/>
            <text x="235" y="279" text-anchor="middle" font-size="15.5" font-weight="700" fill="#5B21B6">HWC → CHW (transpose 2,0,1)</text>
            <rect x="52" y="320" width="366" height="58" rx="10" fill="#D5F2E6" stroke="#0B8A5F" stroke-width="2"/>
            <text x="235" y="355" text-anchor="middle" font-size="15.5" font-weight="700" fill="#065F46">배치 축 추가 → (1, C, H, W)</text>

            <rect x="480" y="24" width="440" height="390" rx="18" fill="#F8FAFC" stroke="#CBD5E1" stroke-width="2"/>
            <text x="700" y="58" text-anchor="middle" font-size="19" font-weight="800" fill="#0F1B3D">2. Letterbox 패딩 (비율 보존)</text>
            <rect x="520" y="112" width="150" height="90" rx="8" fill="#BFDBFE" stroke="#2563EB" stroke-width="2.2"/>
            <text x="595" y="162" text-anchor="middle" font-size="14" font-weight="700" fill="#1E3A8A">원본 640×480</text>
            <text x="698" y="164" text-anchor="middle" font-size="26" font-weight="800" fill="#0B8A5F">→</text>
            <rect x="726" y="88" width="160" height="160" rx="8" fill="#94A3B8" stroke="#475569" stroke-width="2.2"/>
            <rect x="726" y="108" width="160" height="120" rx="0" fill="#BFDBFE" stroke="#2563EB" stroke-width="2"/>
            <text x="806" y="172" text-anchor="middle" font-size="13.5" font-weight="700" fill="#1E3A8A">640×640</text>
            <text x="806" y="276" text-anchor="middle" font-size="14.5" font-weight="700" fill="#334155">상·하 회색 여백(114) 채움</text>
            <rect x="515" y="308" width="370" height="72" rx="10" fill="#FEF2F2" stroke="#FCA5A5" stroke-width="1.8"/>
            <text x="700" y="338" text-anchor="middle" font-size="14.5" font-weight="700" fill="#B91C1C">BBox 좌표는 scale + pad 만큼</text>
            <text x="700" y="362" text-anchor="middle" font-size="14" fill="#991B1B">정확히 함께 이동·축소해야 함!</text>
          </svg>
        </div>`;
      A(svgCard, 'up', 0.1, { dur: 0.42 });

      const rightCard = card(el, { x: 1150, y: 205, w: 670, h: 615, pad: 26 });
      rightCard.innerHTML = `<div class="h4" style="margin-bottom:14px">Ch.07 핵심 실무 원칙</div>
        <div class="mini-card-grid" style="grid-template-columns:1fr;gap:14px">
          <div class="mini-card"><strong>1. COCO ↔ YOLO 포맷 변환</strong><span>COCO 절대좌표(<code>x, y, w, h</code>)를 YOLO 정규화 중심좌표(<code>cx, cy, w, h</code>)로 정확히 변환합니다.</span></div>
          <div class="mini-card"><strong>2. EDA 라벨 결함 검사</strong><span>이미지 범위 이탈, 음수 너비/높이, 클래스 누락, 고아 라벨을 학습 전에 먼저 차단합니다.</span></div>
          <div class="mini-card"><strong>3. AlbumentationsX 동기화</strong><span><code>pip install albumentationsx</code>(<code>import albumentations as A</code>)의 <code>BboxParams(coord_format="coco")</code>로 박스까지 동기 변환합니다.</span></div>
        </div>`;
      A(rightCard, 'up', 0.18, { dur: 0.42 });
    },
  });

  DECK.slide({
    id: 'ch07-table',
    part: 'p3',
    chap: 'Ch.07 비교표 (2/4)',
    theme: 'paper',
    title: 'Ch.07 · COCO vs YOLO 포맷 & AlbumentationsX 증강 전략',
    notes: '데이터셋 포맷 차이와 안전 증강 파라미터의 핵심을 비교합니다.',
    build(el, A) {
      const T = title(el, 'PART 3 · CH.07 FORMAT & AUGMENTATION', 'COCO vs YOLO <span class="hl">포맷 &amp; 증강 비교표</span>', { y: 46 });
      A(T.t, 'up', 0, { dur: 0.4 });

      const c1 = card(el, { x: 100, y: 205, w: 1720, h: 315, pad: 24 });
      c1.innerHTML = `<div class="h4" style="margin-bottom:10px">객체 검출 어노테이션 포맷 비교</div>
        <div class="table-wrapper" tabindex="0" role="region" aria-label="COCO 대 YOLO 포맷 비교표">
          <table class="tbl tbl-sm">
            <thead><tr><th scope="col">포맷</th><th scope="col">파일 구조</th><th scope="col">좌표 기준</th><th scope="col">좌표 범위</th></tr></thead>
            <tbody>
              <tr><th scope="row">COCO JSON</th><td>단일 JSON 파일</td><td>좌상단 (<code>x_min, y_min, w, h</code>)</td><td>픽셀 절대값</td></tr>
              <tr><th scope="row">YOLO TXT</th><td>이미지별 <code>.txt</code> + <code>data.yaml</code></td><td>중심점 (<code>cx, cy, w, h</code>)</td><td><b>0.0 ~ 1.0 정규화</b></td></tr>
            </tbody>
          </table>
        </div>`;
      A(c1, 'up', 0.1, { dur: 0.4 });

      const c2 = card(el, { x: 100, y: 550, w: 1720, h: 310, pad: 24 });
      c2.innerHTML = `<div class="h4" style="margin-bottom:10px">AlbumentationsX 대표 증강과 BBox 안전 규칙</div>
        <div class="table-wrapper" tabindex="0" role="region" aria-label="증강 기법 비교">
          <table class="tbl tbl-sm">
            <thead><tr><th scope="col">분류</th><th scope="col">대표 변환</th><th scope="col">BBox 좌표 영향</th><th scope="col">안전 옵션</th></tr></thead>
            <tbody>
              <tr><th scope="row">기하 증강</th><td>HorizontalFlip, ShiftScaleRotate</td><td><b>함께 변환 필수</b></td><td><code>min_visibility=0.3</code></td></tr>
              <tr><th scope="row">광학 증강</th><td>RandomBrightnessContrast, GaussNoise</td><td>변화 없음</td><td>과도한 색상 변조 지양</td></tr>
              <tr><th scope="row">시각 검증</th><td>BBox·Mask 오버레이 (L1_05)</td><td>정합성 육안 확인</td><td>학습 전 샘플 그리드 필수 저장</td></tr>
            </tbody>
          </table>
        </div>`;
      A(c2, 'up', 0.18, { dur: 0.4 });
    },
  });

  DECK.slide({
    id: 'ch07-viz',
    part: 'p3',
    chap: 'Ch.07 시각화 (3/4)',
    theme: 'white',
    title: 'Ch.07 · 시각화 대시보드 (딥러닝 전처리 & 증강)',
    notes: 'Ch.07 시각화 대시보드 링크입니다.',
    build(el, A) {
      vizLayout(el, A, {
        kicker: 'PART 3 · CH.07 VISUAL DASHBOARD',
        heading: 'Ch.07 <span class="hb">딥러닝 전처리 &amp; 증강</span> 시각화',
        href: 'viz/ch07_dl_prep_and_augmentation.html',
        iframeTitle: 'Ch.07 딥러닝 전처리와 증강 시각화 대시보드',
        leftTitle: '관찰 포인트',
        bullets: [
          '<b>HWC → CHW</b>: OpenCV는 <code>(480,640,3)</code>, PyTorch는 <code>(3,480,640)</code>입니다.',
          '<b>Letterbox</b>로 비율을 유지해야 작은 결함이나 세로로 긴 부품이 찌그러지지 않습니다.',
          '<b>L3 비디오→데이터셋 CLI</b>는 Ch.06 키프레임 추출과 Ch.07 전처리를 하나로 묶습니다.',
        ],
        links: [['doc', 'Ch.07 교안', 'docs/ch07_dl_prep_and_augmentation.md']],
      });
    },
  });

  DECK.slide({
    id: 'ch07-code',
    part: 'p3',
    chap: 'Ch.07 코드 허브 (4/4)',
    theme: 'paper',
    title: 'Ch.07 · GitHub 실습 코드 & 노트북 바로가기',
    notes: 'Ch.07 L1_intro 5쌍, L2_practice 2개, L3_advanced 1개 파일 링크를 제공합니다.',
    build(el, A) {
      codeNavSlide(el, A, {
        kicker: 'PART 3 · CH.07 CODE HUB',
        heading: 'Ch.07 딥러닝·증강 <span class="hl">GitHub 코드 바로가기</span>',
        docPath: 'docs/ch07_dl_prep_and_augmentation.md',
        readmePath: 'chapters/ch07_dl_prep_and_augmentation/README.md',
        vizHref: 'viz/ch07_dl_prep_and_augmentation.html',
        flowSteps: [
          { badge: 'L1-01~02', title: '텐서·Letterbox', tone: 'violet' },
          { badge: 'L1-03', title: 'AlbumentationsX', tone: 'blue' },
          { badge: 'L1-04~05', title: 'COCO↔YOLO·시각화', tone: 'teal' },
          { badge: 'L2-01~02', title: 'BBox 증강·EDA', tone: 'amber' },
          { badge: 'L3-03', title: '비디오→데이터셋 CLI', tone: 'green' },
        ],
        files: [
          { level: 'L1_intro', title: 'L1_01_hwc_chw_normalize_tensor', desc: 'BGR→RGB, 정규화, HWC→CHW 텐서 변환', output: 'tensor 요약', links: [['ipynb', '.ipynb', 'chapters/ch07_dl_prep_and_augmentation/L1_intro/L1_01_hwc_chw_normalize_tensor.ipynb'], ['py', '.py', 'chapters/ch07_dl_prep_and_augmentation/L1_intro/L1_01_hwc_chw_normalize_tensor.py']] },
          { level: 'L1_intro', title: 'L1_02_yolo_letterbox_padding', desc: '비율 유지 Letterbox 패딩 및 좌표 역변환', output: 'letterbox PNG', links: [['ipynb', '.ipynb', 'chapters/ch07_dl_prep_and_augmentation/L1_intro/L1_02_yolo_letterbox_padding.ipynb'], ['py', '.py', 'chapters/ch07_dl_prep_and_augmentation/L1_intro/L1_02_yolo_letterbox_padding.py']] },
          { level: 'L1_intro', title: 'L1_03_albumentations_basic', desc: 'AlbumentationsX 기본 광학·기하 증강 파이프라인', output: 'aug 그리드', links: [['ipynb', '.ipynb', 'chapters/ch07_dl_prep_and_augmentation/L1_intro/L1_03_albumentations_basic.ipynb'], ['py', '.py', 'chapters/ch07_dl_prep_and_augmentation/L1_intro/L1_03_albumentations_basic.py']] },
          { level: 'L1_intro', title: 'L1_04_coco_yolo_bbox_convert', desc: 'COCO JSON ↔ YOLO TXT 좌표 상호 변환', output: '변환 검증 JSON', links: [['ipynb', '.ipynb', 'chapters/ch07_dl_prep_and_augmentation/L1_intro/L1_04_coco_yolo_bbox_convert.ipynb'], ['py', '.py', 'chapters/ch07_dl_prep_and_augmentation/L1_intro/L1_04_coco_yolo_bbox_convert.py']] },
          { level: 'L1_intro', title: 'L1_05_bbox_mask_overlay_viz', desc: 'BBox·마스크 오버레이 정합성 육안 검증', output: 'overlay PNG', links: [['ipynb', '.ipynb', 'chapters/ch07_dl_prep_and_augmentation/L1_intro/L1_05_bbox_mask_overlay_viz.ipynb'], ['py', '.py', 'chapters/ch07_dl_prep_and_augmentation/L1_intro/L1_05_bbox_mask_overlay_viz.py']] },
          { level: 'L2_practice', title: 'L2_01_albumentations_bbox_pipeline', desc: 'BBox 동기화 증강 배치 생성 및 저장', output: 'aug_dataset/', links: [['py', '.py', 'chapters/ch07_dl_prep_and_augmentation/L2_practice/L2_01_albumentations_bbox_pipeline.py']] },
          { level: 'L2_practice', title: 'L2_02_dataset_eda_validator', desc: '범위 이탈·음수 크기·클래스 분포 EDA 진단', output: 'eda_report.json', links: [['py', '.py', 'chapters/ch07_dl_prep_and_augmentation/L2_practice/L2_02_dataset_eda_validator.py']] },
          { level: 'L3_advanced', title: 'L3_03_video_to_dataset_cli', desc: 'MP4 키프레임 추출 → Letterbox/증강 → 데이터셋 CLI', output: 'dataset_out/', links: [['py', '.py', 'chapters/ch07_dl_prep_and_augmentation/L3_advanced/L3_03_video_to_dataset_cli.py']] },
        ],
      });
    },
  });
})();
