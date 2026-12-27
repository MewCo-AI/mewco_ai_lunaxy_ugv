(function () {
  const map = {'\u2139':"info",'\u2194':"arrow-left-right",'\u21a9':"back",'\u23ed':"skip-forward",'\u23ee':"skip-back",'\u23f0':"clock",'\u23f3':"hourglass",'\u23f8':"pause",'\u23f9':"stop",'\u25a0':"stop",'\u25a1':"stop",'\u25b2':"chevron-up",'\u25b6':"play",'\u25bc':"chevron-down",'\u25c0':"arrow-left",'\u2600':"sun",'\u2601':"cloud",'\u2699':"settings",'\u26a0':"warning",'\u26a1':"zap",'\u26aa':"dot-muted",'\u26c5':"cloud-sun",'\u2705':"check-circle",'\u2714':"check",'\u2715':"close",'\u274c':"cross-circle",'\u2753':"help",'\u2795':"plus",'\u2796':"minus",'\u27a1':"arrow-right",'\u{1f17f}':"parking",'\u{1f193}':"unlock",'\u{1f198}':"sos",'\u{1f304}':"sunrise",'\u{1f305}':"sunrise",'\u{1f307}':"sunset",'\u{1f310}':"globe",'\u{1f319}':"moon",'\u{1f321}':"thermometer",'\u{1f324}':"cloud-sun",'\u{1f326}':"cloud-drizzle",'\u{1f327}':"cloud-rain",'\u{1f329}':"cloud-storm",'\u{1f32b}':"cloud-fog",'\u{1f399}':"mic",'\u{1f39b}':"sliders",'\u{1f3a4}':"mic",'\u{1f3a7}':"headphones",'\u{1f3a8}':"palette",'\u{1f3ae}':"gamepad",'\u{1f3af}':"target",'\u{1f3b5}':"music",'\u{1f3cd}':"motorcycle",'\u{1f3e0}':"home",'\u{1f3e2}':"building",'\u{1f407}':"rabbit",'\u{1f422}':"turtle",'\u{1f427}':"chat",'\u{1f441}':"eye",'\u{1f44b}':"hand",'\u{1f44f}':"clap",'\u{1f464}':"user-round",'\u{1f465}':"users",'\u{1f4a1}':"bulb",'\u{1f4a4}':"moon",'\u{1f4a7}':"droplet",'\u{1f4a8}':"wind",'\u{1f4ac}':"chat",'\u{1f4bb}':"laptop",'\u{1f4be}':"save",'\u{1f4c4}':"file",'\u{1f4cb}':"clipboard",'\u{1f4cc}':"pin",'\u{1f4da}':"books",'\u{1f4dd}':"note",'\u{1f4de}':"phone",'\u{1f4e1}':"radar",'\u{1f4e2}':"megaphone",'\u{1f4e4}':"upload",'\u{1f4e5}':"download",'\u{1f4e6}':"package",'\u{1f4f0}':"news",'\u{1f4f1}':"mobile",'\u{1f4f4}':"phone-off",'\u{1f4f6}':"signal-4",'\u{1f4f7}':"camera",'\u{1f4f8}':"camera",'\u{1f4f9}':"video",'\u{1f4fa}':"tv",'\u{1f4fb}':"radio",'\u{1f500}':"shuffle",'\u{1f501}':"repeat",'\u{1f502}':"repeat-one",'\u{1f504}':"refresh",'\u{1f50a}':"volume",'\u{1f50b}':"battery",'\u{1f50c}':"plug",'\u{1f50d}':"search",'\u{1f511}':"key",'\u{1f512}':"lock",'\u{1f513}':"unlock",'\u{1f517}':"link",'\u{1f519}':"back",'\u{1f527}':"wrench",'\u{1f532}':"cpu",'\u{1f534}':"dot-red",'\u{1f5bc}':"image",'\u{1f5c2}':"folders",'\u{1f5d1}':"trash",'\u{1f5e3}':"speech",'\u{1f5fa}':"map",'\u{1f648}':"eye-off",'\u{1f64f}':"hand",'\u{1f680}':"rocket",'\u{1f686}':"train",'\u{1f68c}':"bus",'\u{1f697}':"car",'\u{1f69b}':"truck",'\u{1f6a6}':"traffic",'\u{1f6b2}':"bike",'\u{1f6b6}':"walk",'\u{1f6d1}':"stop-sign",'\u{1f6d2}':"cart",'\u{1f6dc}':"wifi-4",'\u{1f6de}':"wheel",'\u{1f6e0}':"tools",'\u{1f6e1}':"shield",'\u{1f6e3}':"road",'\u{1f6f0}':"satellite",'\u{1f6f5}':"scooter",'\u{1f7e1}':"dot-yellow",'\u{1f7e2}':"dot-green",'\u{1f916}':"bot",'\u{1f9cd}':"person",'\u{1f9d1}':"user",'\u{1f9e0}':"brain",'\u{1f9e9}':"puzzle",'\u{1f9f9}':"broom"};
  const classes = {"dot-green":"ico-fill ico-green","dot-muted":"ico-fill ico-muted","dot-red":"ico-fill ico-red","dot-yellow":"ico-fill ico-yellow","pause":"ico-fill","play":"ico-fill","skip-back":"ico-fill","skip-forward":"ico-fill","stop":"ico-fill","qq":"ico-fill"};
  const marks = {'\ue000':"arrow-left",'\ue001':"arrow-left-right",'\ue002':"arrow-right",'\ue003':"back",'\ue004':"battery",'\ue005':"bike",'\ue006':"books",'\ue007':"bot",'\ue008':"brain",'\ue009':"broom",'\ue00a':"building",'\ue00b':"bulb",'\ue00c':"bus",'\ue00d':"camera",'\ue00e':"car",'\ue00f':"carousel",'\ue010':"cart",'\ue011':"chat",'\ue012':"check",'\ue013':"check-circle",'\ue014':"chevron-down",'\ue015':"chevron-up",'\ue016':"clap",'\ue017':"clipboard",'\ue018':"clock",'\ue019':"close",'\ue01a':"cloud",'\ue01b':"cloud-drizzle",'\ue01c':"cloud-fog",'\ue01d':"cloud-rain",'\ue01e':"cloud-storm",'\ue01f':"cloud-sun",'\ue020':"cpu",'\ue021':"cross-circle",'\ue022':"dot-green",'\ue023':"dot-muted",'\ue024':"dot-red",'\ue025':"dot-yellow",'\ue026':"download",'\ue027':"droplet",'\ue028':"eye",'\ue029':"eye-off",'\ue02a':"file",'\ue02b':"folder",'\ue02c':"folders",'\ue02d':"gamepad",'\ue02e':"globe",'\ue02f':"hand",'\ue030':"headphones",'\ue031':"help",'\ue032':"home",'\ue033':"hourglass",'\ue034':"image",'\ue035':"info",'\ue036':"key",'\ue037':"laptop",'\ue038':"life-buoy",'\ue039':"link",'\ue03a':"lock",'\ue03b':"map",'\ue03c':"megaphone",'\ue03d':"mic",'\ue03e':"minus",'\ue03f':"mobile",'\ue040':"moon",'\ue041':"motorcycle",'\ue042':"music",'\ue043':"network",'\ue044':"news",'\ue045':"note",'\ue046':"package",'\ue047':"palette",'\ue048':"parking",'\ue049':"pause",'\ue04a':"person",'\ue04b':"phone",'\ue04c':"phone-off",'\ue04d':"pin",'\ue04e':"play",'\ue04f':"plug",'\ue050':"plus",'\ue051':"puzzle",'\ue052':"rabbit",'\ue053':"radar",'\ue054':"radio",'\ue055':"refresh",'\ue056':"repeat",'\ue057':"repeat-one",'\ue058':"road",'\ue059':"rocket",'\ue05a':"satellite",'\ue05b':"save",'\ue05c':"scooter",'\ue05d':"search",'\ue05e':"settings",'\ue05f':"shield",'\ue060':"shuffle",'\ue061':"signal-4",'\ue062':"skip-back",'\ue063':"skip-forward",'\ue064':"sliders",'\ue065':"sos",'\ue066':"speech",'\ue067':"stop",'\ue068':"stop-sign",'\ue069':"sun",'\ue06a':"sunrise",'\ue06b':"sunset",'\ue06c':"target",'\ue06d':"thermometer",'\ue06e':"tools",'\ue06f':"traffic",'\ue070':"train",'\ue071':"trash",'\ue072':"truck",'\ue073':"turtle",'\ue074':"tv",'\ue075':"unlock",'\ue076':"upload",'\ue077':"user",'\ue078':"user-round",'\ue079':"users",'\ue07a':"video",'\ue07b':"volume",'\ue07c':"walk",'\ue07d':"warning",'\ue07e':"wheel",'\ue07f':"wifi-4",'\ue080':"wind",'\ue081':"wrench",'\ue082':"zap",'\ue083':"zoom",'\ue084':"bluetooth"};
  const seq = new RegExp('[\ue000-\uf8ff\u2100-\u214f\u2190-\u21ff\u2300-\u23ff\u25a0-\u25ff\u2600-\u27bf\u2b00-\u2bff\u{1f000}-\u{1faff}]+(?:\ufe0f?[\u200d\ufe0f][\ue000-\uf8ff\u2100-\u214f\u2190-\u21ff\u2300-\u23ff\u25a0-\u25ff\u2600-\u27bf\u2b00-\u2bff\u{1f000}-\u{1faff}]*)*', 'gu');
  const escapeHtml = (s) => String(s).replace(/[&<>"']/g, (m) => ({'&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;'}[m]));
  const nameOf = (token) => {
    const parts = Array.from(token.replace(/\ufe0f|\u200d/g, ''));
    for (const part of parts) {
      if (marks[part]) return marks[part];
      if (map[part]) return map[part];
    }
    return '';
  };
  const icon = (name, extra) => '<svg class="' + ('icon ' + (classes[name] || '') + (extra || '')).trim().replace(/\s+/g, ' ') + '"><use href="/dist/assets/icons.svg#' + name + '"></use></svg>';
  const hasIcon = (text) => { seq.lastIndex = 0; return seq.test(text); };
  const ico = icon;
  const icoText = (text) => escapeHtml(text).replace(seq, (token) => {
    const name = nameOf(token);
    return name ? icon(name) : token;
  });
  window.ico = ico;
  window.icoText = icoText;
  window.icoInit = function () {
    const walker = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT, {
      acceptNode(node) {
        const parent = node.parentElement;
        if (!parent || parent.closest('script,style,textarea,svg,canvas')) return NodeFilter.FILTER_REJECT;
        return hasIcon(node.nodeValue) ? NodeFilter.FILTER_ACCEPT : NodeFilter.FILTER_REJECT;
      }
    });
    const nodes = [];
    while (walker.nextNode()) nodes.push(walker.currentNode);
    for (const node of nodes) {
      const text = node.nodeValue;
      if (!hasIcon(text)) continue;
      const frag = document.createDocumentFragment();
      let last = 0;
      seq.lastIndex = 0;
      let match;
      while ((match = seq.exec(text))) {
        const name = nameOf(match[0]);
        if (!name) continue;
        if (match.index > last) frag.appendChild(document.createTextNode(text.slice(last, match.index)));
        const box = document.createElement('span');
        box.innerHTML = icon(name);
        frag.appendChild(box.firstChild);
        last = match.index + match[0].length;
      }
      if (last === 0) continue;
      if (last < text.length) frag.appendChild(document.createTextNode(text.slice(last)));
      node.parentNode.replaceChild(frag, node);
    }
  };
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', window.icoInit);
  else window.icoInit();
  new MutationObserver(() => {
    if (window.icoPending) return;
    window.icoPending = true;
    (window.requestAnimationFrame || ((fn) => setTimeout(fn, 16)))(() => {
      window.icoPending = false;
      window.icoInit();
    });
  }).observe(document.documentElement || document, {childList: true, subtree: true, characterData: true});
})();
