import re

file_path = 'index.html'

with open(file_path, 'r', encoding='utf-8') as f:
    html = f.read()

# 1. Switch CDN to Cloudflare (more reliable)
html = html.replace('https://cdn.jsdelivr.net/npm/chart.js@4.4.2/dist/chart.umd.min.js', 
                    'https://cdnjs.cloudflare.com/ajax/libs/Chart.js/4.4.1/chart.umd.min.js')

# 2. Add Error Output to Body if Chart.js fails
html = html.replace('<body>', '<body>\n\n<div id="errorBox" style="color: red; padding: 20px; display: none;"></div>\n')
html = html.replace('/* ══════════════════════════════════════════════════════', 
                    'if (typeof Chart === "undefined") { document.getElementById("errorBox").style.display="block"; document.getElementById("errorBox").innerText="Lỗi: Không tải được Chart.js từ Internet. Hãy kiểm tra mạng!"; }\n/* ══════════════════════════════════════════════════════')

# 3. Handle emojis and dashes
html = html.replace('—', '-')
emojis_to_remove = ['🖥️', '🐋', '⚡', '📈', '⏱', '💾', '📊', '✅', '⚠️', '🎓', '💰', '📋', '📁', '⭕']
for emoji in emojis_to_remove:
    html = html.replace(emoji + ' ', '')
    html = html.replace(emoji, '')

html = html.replace("content:'✅'", "content:'+'").replace("content:'⚠️'", "content:'-'")

# 4. Light/Dark Mode CSS
css_injections = """
:root {
  --bg: #060b18; --bg2: #0d1526; --bg3: #111f35;
  --card: #0f1c30; --border: rgba(255,255,255,0.07);
  --text: #e2e8f0; --muted: #64748b; --sub: #94a3b8;
}
html[data-theme='light'] {
  --bg: #f8fafc; --bg2: #f1f5f9; --bg3: #e2e8f0;
  --card: #ffffff; --border: rgba(0,0,0,0.1);
  --text: #0f172a; --muted: #64748b; --sub: #475569;
}
html[data-theme='light'] .hero h1 { background: none; color: #0f172a; -webkit-text-fill-color: initial; }
.theme-toggle {
  position: absolute; top: 20px; right: 48px; z-index: 999;
  background: var(--card); border: 1px solid var(--border); color: var(--text);
  padding: 8px 16px; border-radius: 20px; cursor: pointer; font-weight: 600;
  transition: 0.2s;
}
.theme-toggle:hover { border-color: rgba(139,92,246,0.5); }
"""
html = html.replace(':root{\n  --bg:#060b18;--bg2:#0d1526;--bg3:#111f35;\n  --card:#0f1c30;--border:rgba(255,255,255,0.07);', 
                    css_injections.replace(':root {\n  --bg: #060b18; --bg2: #0d1526; --bg3: #111f35;\n  --card: #0f1c30; --border: rgba(255,255,255,0.07);\n  --text: #e2e8f0; --muted: #64748b; --sub: #94a3b8;\n}', ':root{'))

# 5. Add Light/Dark Mode Button
html = html.replace('<div class="hero">', '<button class="theme-toggle" onclick="toggleTheme()">Light / Dark</button>\n<div class="hero">')

# 6. Add JS logic for theme
theme_js = """
function toggleTheme() {
  const html = document.documentElement;
  const newTheme = html.getAttribute('data-theme') === 'light' ? 'dark' : 'light';
  html.setAttribute('data-theme', newTheme);
  
  // Update Chart Globals
  const isLight = newTheme === 'light';
  Chart.defaults.color = isLight ? '#475569' : '#64748b';
  const gridColor = isLight ? 'rgba(0,0,0,0.06)' : 'rgba(255,255,255,0.04)';
  
  // Re-build charts
  Chart.helpers.each(Chart.instances, function(instance){
    instance.options.scales.x.grid.color = gridColor;
    instance.options.scales.y.grid.color = gridColor;
    if(instance.options.scales.y.title) {
        instance.options.scales.y.title.color = isLight ? '#475569' : '#64748b';
    }
    instance.update();
  });
}
"""
html = html.replace('buildCompTable();\n</script>', 'buildCompTable();\n' + theme_js + '\n</script>')

with open(file_path, 'w', encoding='utf-8') as f:
    f.write(html)
