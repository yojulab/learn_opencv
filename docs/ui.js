/* UI 컴포넌트 헬퍼 — 결정론적 순수 SVG 다이어그램·표·GitHub 코드 링크 전용 빌더 */
(function () {
  'use strict';
  const { css, h, REPO_URL } = DECK;
  const BLOB_BASE = `${REPO_URL}/blob/main/`;
  const TREE_BASE = `${REPO_URL}/tree/main/`;

  let _svgUid = 0;
  function nextUid(prefix = 'dg') {
    _svgUid += 1;
    return `${prefix}-${_svgUid}`;
  }

  function place(el, x, y, w, hh) {
    el.classList.add('abs');
    css(el, { left: x + 'px', top: y + 'px' });
    if (w != null) el.style.width = w + 'px';
    if (hh != null) el.style.height = hh + 'px';
    return el;
  }

  function box(parent, x, y, w, hh, cls = '', html = '') {
    return place(h('div', cls, parent, html), x, y, w, hh);
  }

  function text(parent, cls, html, x, y, w) {
    const e = h('div', cls, parent, html);
    place(e, x, y, w);
    return e;
  }

  function title(parent, kicker, html, o = {}) {
    const x = o.x ?? 100, y = o.y ?? 52, w = o.w ?? 1720;
    const wrap = place(h('div', 'ttl', parent), x, y, w);
    if (kicker) h('div', 'k', wrap, kicker);
    const t = h(o.tag || 'h2', o.cls || 'h2', wrap, html);
    if (kicker) css(t, { marginTop: '10px' });
    if (o.align) css(wrap, { textAlign: o.align });
    return { wrap, t };
  }

  function card(parent, o = {}) {
    const c = h('div', 'card', parent);
    place(c, o.x ?? 100, o.y ?? 215, o.w ?? 520, o.h ?? null);
    if (o.pad != null) css(c, { padding: o.pad + 'px' });
    return c;
  }

  function win(parent, o = {}) {
    const w = h('div', 'win' + (o.dark ? ' dark' : ''), parent);
    place(w, o.x ?? 100, o.y ?? 220, o.w ?? 800, o.h ?? 480);
    const bar = h('div', 'win-bar', w);
    h('div', 'win-dots', bar, '<i></i><i></i><i></i>');
    if (o.title) h('span', '', bar, o.title);
    if (o.right) { const r = h('span', '', bar, o.right); css(r, { marginLeft: 'auto' }); }
    const body = h('div', 'win-body', w);
    return { el: w, body };
  }

  function chip(parent, txt, o = {}) {
    const c = h('span', 'chip' + (o.size ? ' ' + o.size : ''), parent, txt);
    css(c, { background: o.bg || '#DCE6FF', color: o.fg || '#1E4FD0' });
    if (o.x != null) place(c, o.x, o.y);
    return c;
  }

  function esc(str) {
    return String(str ?? '')
      .replace(/&/g, '&amp;')
      .replace(/</g, '&lt;')
      .replace(/>/g, '&gt;')
      .replace(/"/g, '&quot;');
  }

  function abbr(parent, pairs, o = {}) {
    if (!pairs || !pairs.length) return null;
    const bar = h('div', 'abbr-bar' + (o.noChrome ? ' no-chrome' : ''), parent);
    bar.setAttribute('role', 'note');
    bar.setAttribute('aria-label', '영문 약자 전체 표기');
    bar.innerHTML = `<span class="abbr-tag">Terms</span>` +
      pairs.map(([k, v]) => `<span class="abbr-item"><b>${esc(k)}</b>${esc(v)}</span>`).join('');
    return bar;
  }

  function githubHref(relPath, isTree = false) {
    if (!relPath) return REPO_URL;
    if (/^https?:\/\//.test(relPath)) return relPath;
    return (isTree ? TREE_BASE : BLOB_BASE) + relPath.replace(/^\/+/, '');
  }

  function codeLinkPill(kind, label, relPath, isTree = false) {
    const icons = { ipynb: '📓', py: '🐍', l2: '🛠️', l3: '🚀', doc: '📖', viz: '🎨' };
    const icon = icons[kind] || '🔗';
    const href = kind === 'viz' ? relPath : githubHref(relPath, isTree);
    return `<a class="code-link-pill ${kind}" href="${href}" target="_blank" rel="noopener noreferrer">${icon} ${esc(label)} ↗</a>`;
  }

  // =========================================================================
  // 결정론적 순수 SVG 다이어그램 엔진 (한글 폭 안전 계산 · foreignObject 미사용)
  // =========================================================================
  const TONES = {
    light: {
      slate:  { fill: '#FFFFFF', stroke: '#94A3B8', title: '#0F1B3D', sub: '#475569', pillBg: '#E2E8F0', pillFg: '#334155' },
      blue:   { fill: '#EFF6FF', stroke: '#2563EB', title: '#1E3A8A', sub: '#3B5998', pillBg: '#DBEAFE', pillFg: '#1D4ED8' },
      green:  { fill: '#ECFDF5', stroke: '#0B8A5F', title: '#064E3B', sub: '#047857', pillBg: '#D1FAE5', pillFg: '#065F46' },
      amber:  { fill: '#FFFBEB', stroke: '#D97706', title: '#78350F', sub: '#92400E', pillBg: '#FEF3C7', pillFg: '#92400E' },
      violet: { fill: '#F5F3FF', stroke: '#7C5CFF', title: '#4C1D95', sub: '#5B3FD6', pillBg: '#EDE9FE', pillFg: '#5B21B6' },
      teal:   { fill: '#F0FDFA', stroke: '#0D9488', title: '#134E4A', sub: '#0F766E', pillBg: '#CCFBF1', pillFg: '#115E59' },
      red:    { fill: '#FEF2F2', stroke: '#DC2626', title: '#7F1D1D', sub: '#991B1B', pillBg: '#FEE2E2', pillFg: '#B91C1C' },
      arrow: '#475569',
      edgeBg: '#FFFFFF',
      edgeStroke: '#CBD5E1',
      edgeFg: '#1E293B',
    },
    dark: {
      slate:  { fill: '#172240', stroke: '#64748B', title: '#F8FAFC', sub: '#CBD5E1', pillBg: '#334155', pillFg: '#F1F5F9' },
      blue:   { fill: '#17294F', stroke: '#60A5FA', title: '#EFF6FF', sub: '#BFDBFE', pillBg: 'rgba(59,130,246,.28)', pillFg: '#BFDBFE' },
      green:  { fill: '#0F3329', stroke: '#34D399', title: '#ECFDF5', sub: '#A7F3D0', pillBg: 'rgba(16,185,129,.26)', pillFg: '#A7F3D0' },
      amber:  { fill: '#3B270B', stroke: '#FBBF24', title: '#FEF3C7', sub: '#FDE68A', pillBg: 'rgba(245,158,11,.26)', pillFg: '#FDE68A' },
      violet: { fill: '#281E4E', stroke: '#A78BFA', title: '#F5F3FF', sub: '#DDD6FE', pillBg: 'rgba(139,92,246,.28)', pillFg: '#DDD6FE' },
      teal:   { fill: '#10343A', stroke: '#2DD4BF', title: '#F0FDFA', sub: '#99F6E4', pillBg: 'rgba(20,184,166,.26)', pillFg: '#99F6E4' },
      red:    { fill: '#3D151B', stroke: '#F87171', title: '#FEF2F2', sub: '#FECACA', pillBg: 'rgba(239,68,68,.26)', pillFg: '#FECACA' },
      arrow: '#94A3B8',
      edgeBg: '#0F172A',
      edgeStroke: '#475569',
      edgeFg: '#E2E8F0',
    },
  };

  function getPalette(dark, tone) {
    const set = dark ? TONES.dark : TONES.light;
    return set[tone] || set.blue;
  }

  // 한글/CJK·대문자·소문자 가중치를 넉넉히 적용해 폰트 교체 시에도 절대 잘리지 않게 계산
  function estWidth(str, fontSize) {
    let units = 0;
    for (const ch of String(str ?? '')) {
      const cp = ch.codePointAt(0);
      if (cp > 0x024F) units += 1.08; // 한글, CJK, 기호
      else if (ch === 'W' || ch === 'M' || ch === '%' || ch === '@') units += 0.86;
      else if ((cp >= 65 && cp <= 90) || (cp >= 48 && cp <= 57)) units += 0.72;
      else if (ch === ' ' || ch === '.' || ch === ',' || ch === ':' || ch === '·') units += 0.44;
      else units += 0.60;
    }
    return units * fontSize;
  }

  function normNode(raw, defaultTone = 'blue') {
    if (typeof raw === 'string') {
      const parts = raw.split('\n');
      return { title: parts[0], sub: parts[1] || '', tone: defaultTone, badge: '' };
    }
    return {
      title: raw.title || '',
      sub: raw.sub || '',
      tone: raw.tone || defaultTone,
      badge: raw.badge || '',
    };
  }

  function arrowDef(id, color) {
    return `<defs><marker id="${id}" viewBox="0 0 10 10" refX="8.6" refY="5" markerWidth="7.5" markerHeight="7.5" orient="auto-start-reverse"><path d="M 0 1.2 L 9.2 5 L 0 8.8 z" fill="${color}"/></marker></defs>`;
  }

  function drawNode(x, y, w, hh, node, opts = {}) {
    const dark = Boolean(opts.dark);
    const p = getPalette(dark, node.tone);
    const titleSize = opts.titleSize || 22;
    const subSize = opts.subSize || 17;
    const cx = x + w / 2;
    const cy = y + hh / 2;
    const hasSub = Boolean(node.sub);
    const hasBadge = Boolean(node.badge);
    const badgeOffset = hasBadge ? 9 : 0;

    let inner = `<rect x="${x.toFixed(1)}" y="${y.toFixed(1)}" width="${w.toFixed(1)}" height="${hh.toFixed(1)}" rx="14" fill="${p.fill}" stroke="${p.stroke}" stroke-width="2.4"/>`;

    if (hasBadge) {
      const bw = Math.max(48, Math.ceil(estWidth(node.badge, 14) + 22));
      const bx = cx - bw / 2;
      const by = y - 13;
      inner += `<rect x="${bx.toFixed(1)}" y="${by.toFixed(1)}" width="${bw}" height="26" rx="13" fill="${p.pillBg}" stroke="${p.stroke}" stroke-width="1.6"/>`;
      inner += `<text x="${cx.toFixed(1)}" y="${(by + 13).toFixed(1)}" dy="0.35em" text-anchor="middle" font-size="14" font-weight="800" fill="${p.pillFg}">${esc(node.badge)}</text>`;
    }

    if (hasSub) {
      const tY = cy - 16 + badgeOffset * 0.45;
      const sY = cy + 17 + badgeOffset * 0.45;
      inner += `<text x="${cx.toFixed(1)}" y="${tY.toFixed(1)}" dy="0.35em" text-anchor="middle" font-size="${titleSize}" font-weight="800" fill="${p.title}">${esc(node.title)}</text>`;
      inner += `<text x="${cx.toFixed(1)}" y="${sY.toFixed(1)}" dy="0.35em" text-anchor="middle" font-size="${subSize}" font-weight="650" fill="${p.sub}">${esc(node.sub)}</text>`;
    } else {
      const tY = cy + badgeOffset * 0.4;
      inner += `<text x="${cx.toFixed(1)}" y="${tY.toFixed(1)}" dy="0.35em" text-anchor="middle" font-size="${titleSize}" font-weight="800" fill="${p.title}">${esc(node.title)}</text>`;
    }
    return inner;
  }

  /**
   * 1) 수평 파이프라인 체인 (LR)
   */
  function chainSvg(rawNodes, opts = {}) {
    const dark = Boolean(opts.dark);
    const palette = dark ? TONES.dark : TONES.light;
    const toneCycle = ['blue', 'green', 'amber', 'violet', 'teal', 'blue'];
    const nodes = (rawNodes || []).map((n, i) => normNode(n, toneCycle[i % toneCycle.length]));
    const hasAnySub = nodes.some((n) => n.sub);
    const hasAnyBadge = nodes.some((n) => n.badge);

    const titleSize = opts.titleSize || (hasAnySub ? 21.5 : 22);
    const subSize = opts.subSize || 16.5;
    const boxH = opts.boxH || (hasAnySub ? 116 : 86);
    const padX = opts.padX || 26;
    const padTop = hasAnyBadge ? 30 : 20;
    const padBot = 20;
    const gap = opts.gap || 58;
    const minW = opts.minW || 180;

    const widths = nodes.map((n) => {
      const wt = estWidth(n.title, titleSize);
      const ws = n.sub ? estWidth(n.sub, subSize) : 0;
      return Math.max(minW, Math.ceil(Math.max(wt, ws) + 56));
    });

    const totalW = padX * 2 + widths.reduce((a, b) => a + b, 0) + Math.max(0, nodes.length - 1) * gap;
    const totalH = padTop + boxH + padBot;
    const midY = padTop + boxH / 2;
    const markerId = nextUid('arr');

    let body = arrowDef(markerId, palette.arrow);
    let curX = padX;
    nodes.forEach((n, i) => {
      const w = widths[i];
      body += drawNode(curX, padTop, w, boxH, n, { dark, titleSize, subSize });
      if (i < nodes.length - 1) {
        const x1 = curX + w + 5;
        const x2 = curX + w + gap - 6;
        body += `<line x1="${x1.toFixed(1)}" y1="${midY.toFixed(1)}" x2="${x2.toFixed(1)}" y2="${midY.toFixed(1)}" stroke="${palette.arrow}" stroke-width="3" marker-end="url(#${markerId})"/>`;
      }
      curX += w + gap;
    });

    const label = opts.ariaLabel || nodes.map((n) => n.title).join(' → ');
    return `<svg viewBox="0 0 ${Math.ceil(totalW)} ${Math.ceil(totalH)}" role="img" aria-label="${esc(label)}">${body}</svg>`;
  }

  /**
   * 2) 다중 화살 분기형 다이어그램 (1 → N, 선택적 merge 지원)
   *    각 분기 행이 넉넉한 세로 높이와 독립된 엣지 라벨 알약을 가져 겹침/잘림 0건
   */
  function branchSvg(spec = {}) {
    const dark = Boolean(spec.dark);
    const palette = dark ? TONES.dark : TONES.light;
    const source = normNode(spec.source || '입력', 'slate');
    const branches = (spec.branches || []).map((b, i) => ({
      edge: b.edge || '',
      node: normNode(b, ['blue', 'slate', 'amber', 'green', 'violet'][i % 5]),
    }));
    const n = branches.length || 1;
    const titleSize = spec.titleSize || 20.5;
    const subSize = spec.subSize || 16;
    const edgeSize = spec.edgeSize || 15.5;

    const padX = spec.padX || 20;
    const padY = spec.padY || 24;
    const rowH = spec.rowH || (branches.some((b) => b.node.sub) ? 98 : 78);
    const rowGap = spec.rowGap || 24;
    const srcH = spec.srcH || (source.sub ? 116 : 90);

    const srcW = Math.max(195, Math.ceil(Math.max(estWidth(source.title, titleSize), estWidth(source.sub, subSize)) + 52));
    const maxEdgeW = branches.reduce((m, b) => Math.max(m, b.edge ? estWidth(b.edge, edgeSize) + 32 : 0), 0);
    const curveW = spec.curveW || 56;
    const edgeGap = maxEdgeW > 0 ? Math.max(150, Math.ceil(maxEdgeW + 28)) : 28;
    const tgtW = Math.max(
      245,
      branches.reduce((m, b) => Math.max(m, Math.ceil(Math.max(estWidth(b.node.title, titleSize), estWidth(b.node.sub, subSize)) + 52)), 0)
    );

    const totalStackH = n * rowH + Math.max(0, n - 1) * rowGap;
    const totalH = Math.max(totalStackH + padY * 2, srcH + padY * 2);
    const totalW = padX * 2 + srcW + curveW + edgeGap + tgtW;

    const srcX = padX;
    const srcY = (totalH - srcH) / 2;
    const srcOutX = srcX + srcW;
    const srcMidY = srcY + srcH / 2;

    const pillStartX = srcOutX + curveW;
    const tgtX = pillStartX + edgeGap;
    const stackTopY = (totalH - totalStackH) / 2;
    const markerId = nextUid('br-arr');

    let body = arrowDef(markerId, palette.arrow);
    body += drawNode(srcX, srcY, srcW, srcH, source, { dark, titleSize, subSize });

    branches.forEach((b, i) => {
      const ty = stackTopY + i * (rowH + rowGap);
      const midY = ty + rowH / 2;
      const c1x = srcOutX + curveW * 0.55;
      const c2x = srcOutX + curveW * 0.45;
      const pEnd = tgtX - 7;

      // 부드러운 베지어 분기 곡선 + 수평 직선 구간 (라벨 알약 전용 공간)
      body += `<path d="M ${(srcOutX + 2).toFixed(1)} ${srcMidY.toFixed(1)} C ${c1x.toFixed(1)} ${srcMidY.toFixed(1)}, ${c2x.toFixed(1)} ${midY.toFixed(1)}, ${pillStartX.toFixed(1)} ${midY.toFixed(1)} L ${pEnd.toFixed(1)} ${midY.toFixed(1)}" fill="none" stroke="${palette.arrow}" stroke-width="2.6" marker-end="url(#${markerId})"/>`;

      if (b.edge) {
        const ew = Math.ceil(estWidth(b.edge, edgeSize) + 28);
        const eh = 34;
        const ex = pillStartX + (edgeGap - 10 - ew) / 2;
        const ey = midY - eh / 2;
        body += `<rect x="${ex.toFixed(1)}" y="${ey.toFixed(1)}" width="${ew}" height="${eh}" rx="17" fill="${palette.edgeBg}" stroke="${palette.edgeStroke}" stroke-width="1.6"/>`;
        body += `<text x="${(ex + ew / 2).toFixed(1)}" y="${midY.toFixed(1)}" dy="0.35em" text-anchor="middle" font-size="${edgeSize}" font-weight="750" fill="${palette.edgeFg}">${esc(b.edge)}</text>`;
      }

      body += drawNode(tgtX, ty, tgtW, rowH, b.node, { dark, titleSize, subSize });
    });

    const label = spec.ariaLabel || `${source.title} 분기 다이어그램`;
    return `<svg viewBox="0 0 ${Math.ceil(totalW)} ${Math.ceil(totalH)}" role="img" aria-label="${esc(label)}">${body}</svg>`;
  }

  /**
   * 3) 2열 × 3행 스네이크/그리드 흐름 (Part 인트로 전용 — 780×485 공간에 꽉 차는 큰 박스)
   */
  function snakeGridSvg(rawNodes, opts = {}) {
    const dark = Boolean(opts.dark);
    const palette = dark ? TONES.dark : TONES.light;
    const toneCycle = ['slate', 'blue', 'green', 'amber', 'violet', 'teal'];
    const nodes = (rawNodes || []).map((n, i) => normNode(n, toneCycle[i % toneCycle.length]));

    const padX = 24;
    const padY = 28;
    const boxW = opts.boxW || 336;
    const boxH = opts.boxH || 110;
    const colGap = opts.colGap || 62;
    const rowGap = opts.rowGap || 62;
    const totalW = padX * 2 + boxW * 2 + colGap;
    const rows = Math.ceil(nodes.length / 2);
    const totalH = padY * 2 + rows * boxH + Math.max(0, rows - 1) * rowGap;
    const markerId = nextUid('sg-arr');

    let body = arrowDef(markerId, palette.arrow);

    const coords = nodes.map((_, i) => {
      const r = Math.floor(i / 2);
      const isOddRow = r % 2 === 1;
      const col = isOddRow ? 1 - (i % 2) : (i % 2);
      const x = padX + col * (boxW + colGap);
      const y = padY + r * (boxH + rowGap);
      return { x, y, r, col };
    });

    // 화살표 연결 (0→1→2→3→4→5 스네이크 경로)
    for (let i = 0; i < nodes.length - 1; i++) {
      const a = coords[i];
      const b = coords[i + 1];
      if (a.r === b.r) {
        if (b.x > a.x) {
          body += `<line x1="${a.x + boxW + 4}" y1="${a.y + boxH / 2}" x2="${b.x - 6}" y2="${b.y + boxH / 2}" stroke="${palette.arrow}" stroke-width="3" marker-end="url(#${markerId})"/>`;
        } else {
          body += `<line x1="${a.x - 4}" y1="${a.y + boxH / 2}" x2="${b.x + boxW + 6}" y2="${b.y + boxH / 2}" stroke="${palette.arrow}" stroke-width="3" marker-end="url(#${markerId})"/>`;
        }
      } else {
        const cx = a.x + boxW / 2;
        const endOffset = nodes[i + 1].badge ? 20 : 8;
        body += `<line x1="${cx}" y1="${a.y + boxH + 4}" x2="${cx}" y2="${b.y - endOffset}" stroke="${palette.arrow}" stroke-width="3" marker-end="url(#${markerId})"/>`;
      }
    }

    nodes.forEach((n, i) => {
      const pt = coords[i];
      body += drawNode(pt.x, pt.y, boxW, boxH, n, { dark, titleSize: 20.5, subSize: 16 });
    });

    const label = opts.ariaLabel || nodes.map((n) => n.title).join(' → ');
    return `<svg viewBox="0 0 ${Math.ceil(totalW)} ${Math.ceil(totalH)}" role="img" aria-label="${esc(label)}">${body}</svg>`;
  }

  function diagramCard(parent, o = {}) {
    const c = card(parent, { x: o.x, y: o.y, w: o.w, h: o.h, pad: o.pad ?? 22 });
    let headHtml = '';
    if (o.title) {
      headHtml = `<div class="row" style="justify-content:space-between;align-items:center;gap:10px;margin-bottom:12px">
        <div class="h4">${o.title}</div>
        ${o.badge ? `<span class="chip" style="background:${o.badgeBg || '#DCE6FF'};color:${o.badgeFg || '#1E4FD0'}">${esc(o.badge)}</span>` : ''}
      </div>`;
    }
    const pad = o.pad ?? 22;
    const maxBh = Math.max(80, o.h - pad * 2 - (o.title ? 54 : 0));
    const bh = o.boxH ? Math.min(o.boxH, maxBh) : maxBh;
    c.innerHTML = `${headHtml}<div class="diagram-box" style="height:${bh}px">${o.svg || ''}</div>`;
    return c;
  }

  function mermaidCard(parent, o = {}) {
    return diagramCard(parent, o);
  }

  function partDividerSlide(el, A, spec) {
    const T = title(el, spec.kicker, spec.heading, { y: 52 });
    A(T.t, 'up', 0, { dur: 0.4 });

    const svg = spec.svg || snakeGridSvg(spec.steps || [], { dark: true, ariaLabel: spec.diagramTitle || '파트 처리 흐름' });
    const left = diagramCard(el, {
      x: 100, y: 215, w: 830, h: 590, pad: 24,
      title: spec.diagramTitle || '이 파트의 전체 흐름',
      badge: spec.badge,
      badgeBg: spec.badgeBg,
      badgeFg: spec.badgeFg,
      svg,
      boxH: 485,
    });
    A(left, 'up', 0.1, { dur: 0.42 });

    const rowsHtml = (spec.rows || []).map(([ch, topic, goal, relPath]) => `
      <tr>
        <th scope="row">${ch}</th>
        <td><b>${topic}</b></td>
        <td>${goal}</td>
        <td>${codeLinkPill('doc', '폴더', relPath, true)}</td>
      </tr>`).join('');

    const right = card(el, { x: 960, y: 215, w: 860, h: 590, pad: 26 });
    right.innerHTML = `
      <div class="h4" style="margin-bottom:12px">${spec.tableTitle || '포함 챕터 & 핵심 학습 목표'}</div>
      <div class="table-wrapper" tabindex="0" role="region" aria-label="${esc(spec.tableTitle || '파트 요약표')}">
        <table class="tbl tbl-sm">
          <thead><tr><th scope="col">챕터</th><th scope="col">주제</th><th scope="col">초급자 눈높이 핵심</th><th scope="col">GitHub</th></tr></thead>
          <tbody>${rowsHtml}</tbody>
        </table>
      </div>
      <div class="mini-card-grid" style="margin-top:20px">
        ${(spec.highlights || []).map(([k, v]) => `<div class="mini-card"><strong>${k}</strong><span>${v}</span></div>`).join('')}
      </div>`;
    A(right, 'up', 0.18, { dur: 0.42 });

    if (spec.callout) {
      const kc = h('div', 'key-callout', el, `<span class="kc-badge">핵심 질문</span><span>${spec.callout}</span>`);
      A(kc, 'up', 0.28, { dur: 0.4 });
    }
    if (spec.abbr) abbr(el, spec.abbr);
  }

  function vizLayout(el, A, spec) {
    const T = title(el, spec.kicker, spec.heading, { y: 50 });
    A(T.t, 'up', 0, { dur: 0.4 });

    const left = card(el, { x: 100, y: 210, w: 630, h: 705, pad: 24 });
    const linksHtml = (spec.links || []).map(([kind, lbl, path, isTree]) => codeLinkPill(kind, lbl, path, isTree)).join('');
    left.innerHTML = `
      <div class="h4" style="margin-bottom:12px">${spec.leftTitle || '입문자 핵심 포인트'}</div>
      <div class="b2" style="font-size:21.5px;line-height:1.56">${(spec.bullets || []).join('<br><br>')}</div>
      ${spec.note ? `<div class="mini-card" style="margin-top:18px"><strong>${spec.noteTitle || '초급자 주의사항'}</strong><span>${spec.note}</span></div>` : ''}
      <div class="link-group" style="margin-top:20px">
        ${codeLinkPill('viz', '시각화 새 창 열기', spec.href)}
        ${linksHtml}
      </div>`;
    A(left, 'up', 0.1, { dur: 0.4 });

    const right = card(el, { x: 760, y: 210, w: 1060, h: 705, pad: 14 });
    right.innerHTML = `<iframe class="viz-frame" src="${spec.href}" title="${esc(spec.iframeTitle || '인터랙티브 시각화')}" loading="lazy"></iframe>`;
    A(right, 'up', 0.18, { dur: 0.4 });

    if (spec.abbr) abbr(el, spec.abbr);
  }

  function codeNavSlide(el, A, spec) {
    const T = title(el, spec.kicker, spec.heading, { y: 46 });
    A(T.t, 'up', 0, { dur: 0.4 });

    const flowSvg = spec.flowSvg || chainSvg(spec.flowSteps || [], {
      boxH: 84,
      titleSize: 21.5,
      gap: 54,
      ariaLabel: `${spec.heading} 학습 순서`,
    });
    const top = diagramCard(el, {
      x: 100, y: 190, w: 1720, h: 196, pad: 16,
      svg: flowSvg,
      boxH: 162,
    });
    A(top, 'up', 0.08, { dur: 0.38 });

    const rowsHtml = (spec.files || []).map((f) => {
      const linkPills = (f.links || []).map(([kind, lbl, relPath, isTree]) => codeLinkPill(kind, lbl, relPath, isTree)).join('');
      return `<tr>
        <th scope="row">${esc(f.level)}</th>
        <td><b>${esc(f.title)}</b></td>
        <td>${f.desc}</td>
        <td>${f.output ? `<code>${esc(f.output)}</code>` : '-'}</td>
        <td><div class="link-group">${linkPills}</div></td>
      </tr>`;
    }).join('');

    const tblCard = card(el, { x: 100, y: 404, w: 1720, h: 506, pad: 20 });
    tblCard.innerHTML = `
      <div class="row" style="justify-content:space-between;align-items:center;gap:12px;margin-bottom:10px;flex-wrap:wrap">
        <div class="h4">GitHub 코드 · 노트북 · 교안 바로가기 (클릭 시 새 탭 열림)</div>
        <div class="link-group">
          ${codeLinkPill('doc', '챕터 교안 (.md)', spec.docPath)}
          ${codeLinkPill('doc', '챕터 README', spec.readmePath)}
          ${codeLinkPill('viz', '시각화 대시보드', spec.vizHref)}
        </div>
      </div>
      <div class="table-wrapper" style="max-height:405px" tabindex="0" role="region" aria-label="${esc(spec.heading)} 코드 링크 목록">
        <table class="tbl tbl-xs">
          <thead>
            <tr>
              <th scope="col" style="width:110px">단계</th>
              <th scope="col" style="width:270px">파일 / 주제</th>
              <th scope="col">입문자 핵심 설명</th>
              <th scope="col" style="width:230px">주요 산출물</th>
              <th scope="col" style="width:280px">바로가기 링크</th>
            </tr>
          </thead>
          <tbody>${rowsHtml}</tbody>
        </table>
      </div>`;
    A(tblCard, 'up', 0.16, { dur: 0.42 });

    if (spec.abbr) abbr(el, spec.abbr);
  }

  window.UI = {
    place, box, text, title, card, win, chip, abbr, esc,
    githubHref, codeLinkPill,
    chainSvg, branchSvg, snakeGridSvg, diagramCard, mermaidCard,
    partDividerSlide, vizLayout, codeNavSlide,
  };
})();
