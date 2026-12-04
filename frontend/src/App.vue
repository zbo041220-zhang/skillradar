<script setup>
// SkillRadar 前端：全宽 + 顶栏标签切换 + 内嵌 SVG 视觉元素
import { ref, onMounted, nextTick, watch } from 'vue'
import * as echarts from 'echarts'

const API = import.meta.env.VITE_API_BASE || 'http://127.0.0.1:8000'

const active = ref('top')
const tabs = [
  { key: 'top', label: '技能榜' },
  { key: 'compare', label: '大厂 vs 小厂' },
  { key: 'level', label: '门槛分布' },
  { key: 'insights', label: '洞察' },
]

const top = ref([])
const big = ref([])
const small = ref([])
const levelDist = ref([])
const meta = ref(null)
const loading = ref(true)
const error = ref('')

const topEl = ref(null)
const bigEl = ref(null)
const smallEl = ref(null)
const levelEl = ref(null)

const insights = [
  {
    title: 'Python 是入场券，沟通能力才是天花板',
    text: '沟通能力出现在 39.4% 的岗位，是 Python（18.1%）的两倍多。技术栈决定能否进面试，软技能决定能否留下。',
  },
  {
    title: '大厂买「工程底子」，小厂买「抗压与责任心」',
    text: 'Redis、分布式系统、数据结构只进大厂前十；抗压、责任心、团队协作只进小厂前十。两者要的人根本不同。',
  },
  {
    title: '「精通」是少数派要求，「熟悉」才是主战场',
    text: '门槛里「熟悉」占 73%，「精通」只占 7.6%。与其焦虑精通，不如把常用技能做到熟悉且讲得清。',
  },
]

function init(el) {
  if (!el) return null
  return echarts.getInstanceByDom(el) || echarts.init(el)
}

function hbar(el, names, values, color, xName, unit = '') {
  const c = init(el)
  if (!c) return
  c.setOption({
    tooltip: { trigger: 'axis', axisPointer: { type: 'shadow' } },
    grid: { left: 130, right: 56, top: 10, bottom: 30 },
    xAxis: { type: 'value', name: xName },
    yAxis: { type: 'category', data: names, inverse: true },
    series: [
      {
        type: 'bar',
        data: values,
        barMaxWidth: 16,
        itemStyle: { color, borderRadius: [0, 3, 3, 0] },
        label: { show: true, position: 'right', formatter: `{c}${unit}`, color: '#475569' },
      },
    ],
  })
}

function render() {
  hbar(topEl.value, top.value.map((s) => s.name), top.value.map((s) => s.count), '#4f46e5', '出现岗位数')
  hbar(bigEl.value, big.value.map((s) => s.name), big.value.map((s) => +(s.rate * 100).toFixed(1)), '#4f46e5', '出现率', '%')
  hbar(smallEl.value, small.value.map((s) => s.name), small.value.map((s) => +(s.rate * 100).toFixed(1)), '#0ea5e9', '出现率', '%')

  const c = init(levelEl.value)
  if (c) {
    c.setOption({
      color: ['#4f46e5', '#818cf8', '#a5b4fc', '#c7d2fe', '#cbd5e1'],
      tooltip: { trigger: 'item', formatter: '{b}: {c}（{d}%）' },
      legend: { bottom: 0, textStyle: { color: '#475569' } },
      series: [
        {
          type: 'pie',
          radius: ['42%', '68%'],
          center: ['50%', '44%'],
          data: levelDist.value.map((d) => ({ name: d.level, value: d.count })),
          label: { formatter: '{b}\n{d}%', color: '#475569' },
        },
      ],
    })
  }
}

function resizeCharts() {
  for (const el of [topEl.value, bigEl.value, smallEl.value, levelEl.value]) {
    if (el) {
      const c = echarts.getInstanceByDom(el)
      if (c) c.resize()
    }
  }
}

async function load() {
  loading.value = true
  error.value = ''
  try {
    const [t, c, l, m] = await Promise.all([
      fetch(`${API}/skills/top?limit=10&tier=all`),
      fetch(`${API}/skills/compare?limit=10`),
      fetch(`${API}/skills/level`),
      fetch(`${API}/meta`),
    ])
    top.value = (await t.json()).data
    const cmp = (await c.json()).data
    big.value = cmp['大厂'] || []
    small.value = cmp['小厂'] || []
    levelDist.value = (await l.json()).data.distribution || []
    meta.value = (await m.json()).data
    await nextTick()
    render()
  } catch (e) {
    error.value = '加载失败：' + e.message + '（后端可能冷启动中，稍等刷新）'
  } finally {
    loading.value = false
  }
}

watch(active, async () => {
  await nextTick()
  resizeCharts()
})

onMounted(load)
</script>

<template>
  <div class="app">
    <header class="topbar">
      <div class="topbar-inner">
        <span class="brand">AI 岗位技能雷达</span>
        <nav class="tabs">
          <button
            v-for="t in tabs"
            :key="t.key"
            :class="{ active: active === t.key }"
            @click="active = t.key"
          >{{ t.label }}</button>
        </nav>
      </div>
    </header>

    <main class="main">
      <!-- 常驻头部：文字 + 雷达视觉 -->
      <div class="masthead">
        <div class="masthead-text">
          <h1>AI 岗位技能雷达</h1>
          <p class="lede">用招聘 JD 数据，回答「企业现在到底要什么人、该学什么」</p>
          <div class="stats" v-if="meta">
            <div class="stat"><strong>{{ meta.jobs_count }}</strong><span>条 JD</span></div>
            <div class="stat"><strong>{{ meta.skills_count }}</strong><span>条技能</span></div>
            <div class="stat"><strong>{{ (meta.crawled_at || '').slice(0, 10) }}</strong><span>数据快照</span></div>
          </div>
          <nav class="links">
            <a href="https://github.com/zbo041220-zhang/skillradar" target="_blank" rel="noopener">GitHub 仓库 ↗</a>
            <a href="https://www.nowcoder.com/jobs/fulltime/center" target="_blank" rel="noopener">数据来源 · 牛客 ↗</a>
          </nav>
        </div>

        <!-- 本地插画随前端一起部署，不依赖第三方图片域名 -->
        <div class="hero-visual">
        <img class="hero-image" src="/images/skillradar-hero.svg" alt="AI 岗位技能数据网络插画" />
        <svg class="radar" viewBox="0 0 200 200" fill="none" aria-hidden="true">
          <defs>
            <linearGradient id="sweep" x1="0" y1="0" x2="1" y2="1">
              <stop offset="0%" stop-color="#4f46e5" stop-opacity="0.28" />
              <stop offset="100%" stop-color="#4f46e5" stop-opacity="0" />
            </linearGradient>
          </defs>
          <circle cx="100" cy="100" r="82" stroke="#c7d2fe" stroke-width="1" opacity="0.7" />
          <circle cx="100" cy="100" r="57" stroke="#c7d2fe" stroke-width="1" opacity="0.7" />
          <circle cx="100" cy="100" r="32" stroke="#c7d2fe" stroke-width="1" opacity="0.7" />
          <line x1="100" y1="18" x2="100" y2="182" stroke="#e2e8f0" stroke-width="1" />
          <line x1="18" y1="100" x2="182" y2="100" stroke="#e2e8f0" stroke-width="1" />
          <line x1="42" y1="42" x2="158" y2="158" stroke="#e2e8f0" stroke-width="1" opacity="0.55" />
          <line x1="158" y1="42" x2="42" y2="158" stroke="#e2e8f0" stroke-width="1" opacity="0.55" />
          <path d="M100,100 L100,18 A82,82 0 0,1 166,55 Z" fill="url(#sweep)" />
          <circle cx="128" cy="66" r="4" fill="#4f46e5" />
          <circle cx="74" cy="121" r="3" fill="#0ea5e9" />
          <circle cx="139" cy="126" r="3.2" fill="#818cf8" />
          <circle cx="90" cy="72" r="2.6" fill="#4f46e5" opacity="0.8" />
          <circle cx="122" cy="155" r="2.6" fill="#0ea5e9" opacity="0.8" />
        </svg>
        </div>
      </div>

      <p v-if="loading" class="loading">加载中…</p>
      <p v-if="error" class="error">{{ error }}</p>

      <!-- 技能榜 -->
      <section v-show="active === 'top'" class="panel">
        <h2>
          <svg class="h2-icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M3 3v18h18" /><path d="M18 17V9" /><path d="M13 17V5" /><path d="M8 17v-3" /></svg>
          技能 Top 10
        </h2>
        <div ref="topEl" class="chart"></div>
        <table>
          <thead>
            <tr><th>#</th><th>技能</th><th>出现岗位数</th><th>出现率</th></tr>
          </thead>
          <tbody>
            <tr v-for="(s, i) in top" :key="s.name">
              <td class="rank">{{ i + 1 }}</td>
              <td>{{ s.name }}</td>
              <td>{{ s.count }}</td>
              <td class="rate">{{ (s.rate * 100).toFixed(1) }}%</td>
            </tr>
          </tbody>
        </table>
      </section>

      <!-- 大厂 vs 小厂 -->
      <section v-show="active === 'compare'" class="panel">
        <h2>
          <svg class="h2-icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><rect x="4" y="2" width="16" height="20" rx="1" /><path d="M9 22v-4h6v4" /><path d="M8 8h.01M12 8h.01M16 8h.01M8 12h.01M12 12h.01M16 12h.01M8 16h.01M12 16h.01M16 16h.01" /></svg>
          大厂 vs 小厂
        </h2>
        <p class="note">按出现率对比（大厂 18 条 JD / 小厂 76 条 JD）</p>
        <div class="grid2">
          <div>
            <h3>大厂 Top 10</h3>
            <div ref="bigEl" class="chart"></div>
          </div>
          <div>
            <h3>小厂 Top 10</h3>
            <div ref="smallEl" class="chart"></div>
          </div>
        </div>
      </section>

      <!-- 门槛 -->
      <section v-show="active === 'level'" class="panel">
        <h2>
          <svg class="h2-icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M12 2 2 7l10 5 10-5-10-5z" /><path d="M2 12l10 5 10-5" /><path d="M2 17l10 5 10-5" /></svg>
          门槛分布
        </h2>
        <p class="note">所有技能里，「了解 / 熟悉 / 精通」各占多少</p>
        <div ref="levelEl" class="chart pie"></div>
      </section>

      <!-- 洞察 -->
      <section v-show="active === 'insights'" class="panel">
        <h2>
          <svg class="h2-icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M9 18h6" /><path d="M10 22h4" /><path d="M15.09 14c.18-.98.65-1.74 1.41-2.5A4.65 4.65 0 0 0 18 8 6 6 0 0 0 6 8c0 1 .23 2.23 1.5 3.5A4.61 4.61 0 0 1 8.91 14" /></svg>
          三个反直觉结论
        </h2>
        <div class="insights">
          <div class="insight" v-for="ins in insights" :key="ins.title">
            <h3>{{ ins.title }}</h3>
            <p>{{ ins.text }}</p>
          </div>
        </div>
        <img class="insights-image" src="/images/skillradar-team.svg" alt="团队协作和数据分析插画" />
      </section>
    </main>

    <footer class="footer">
      <p v-if="meta">
        数据来源：{{ meta.source }} ｜ 样本 {{ meta.jobs_count }} 条 JD / {{ meta.skills_count }} 条技能 ｜ 时点 {{ (meta.crawled_at || '').slice(0, 10) }}
      </p>
      <p class="muted">求职作品 · 单次快照、非实时 · <a href="https://github.com/zbo041220-zhang/skillradar" target="_blank" rel="noopener">源码见 GitHub</a></p>
    </footer>
  </div>
</template>

<style>
* { box-sizing: border-box; }
body {
  margin: 0;
  font-family: -apple-system, "PingFang SC", "Microsoft YaHei", "Segoe UI", sans-serif;
  background: #f8fafc;
  color: #0f172a;
  line-height: 1.7;
}
a { color: #4f46e5; text-decoration: none; }
a:hover { text-decoration: underline; }
a:focus-visible { outline: 2px solid #4f46e5; outline-offset: 2px; border-radius: 2px; }

.app { min-height: 100vh; display: flex; flex-direction: column; }

.topbar {
  position: sticky;
  top: 0;
  z-index: 50;
  background: #0f172a;
  color: #fff;
}
.topbar-inner {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 24px;
  height: 60px;
  padding: 0 32px;
}
.brand { font-weight: 700; font-size: 16px; letter-spacing: 0.5px; white-space: nowrap; }
.tabs { display: flex; gap: 4px; flex-wrap: wrap; }
.tabs button {
  background: none;
  border: none;
  color: rgba(255, 255, 255, 0.65);
  font: inherit;
  font-size: 14px;
  padding: 8px 14px;
  cursor: pointer;
  border-radius: 6px;
  transition: color 0.15s, background 0.15s;
}
.tabs button:hover { color: #fff; background: rgba(255, 255, 255, 0.08); }
.tabs button.active { color: #fff; background: rgba(255, 255, 255, 0.14); box-shadow: inset 0 -2px 0 #818cf8; }

.main { flex: 1; width: 100%; padding: 32px 32px 48px; }

.masthead {
  display: flex;
  align-items: center;
  gap: 40px;
  padding-bottom: 24px;
  border-bottom: 1px solid #e2e8f0;
}
.masthead-text { flex: 1; min-width: 0; }
.masthead h1 {
  margin: 0 0 10px;
  font-size: clamp(28px, 4vw, 38px);
  font-weight: 700;
  letter-spacing: -0.02em;
  text-wrap: balance;
}
.lede { margin: 0 0 20px; font-size: 16px; color: #475569; text-wrap: pretty; }
.stats {
  display: flex;
  gap: 48px;
  flex-wrap: wrap;
  margin: 0 0 18px;
}
.stat strong { display: block; font-size: 28px; font-weight: 700; color: #0f172a; line-height: 1.2; }
.stat span { font-size: 13px; color: #64748b; }
.links { display: flex; gap: 24px; flex-wrap: wrap; }
.links a { font-size: 14px; font-weight: 500; }

.radar { flex: none; width: 210px; height: 210px; }
.hero-visual { position: relative; flex: none; width: 290px; height: 230px; overflow: hidden; border-radius: 14px; background: #19342f; }
.hero-image { width: 100%; height: 100%; object-fit: cover; display: block; opacity: .88; }
.hero-visual .radar { position: absolute; right: 14px; bottom: 8px; width: 150px; height: 150px; filter: drop-shadow(0 2px 12px #10251f); }
.insights-image { display: block; width: 100%; height: 220px; object-fit: cover; margin-top: 20px; border-radius: 12px; }

.loading, .error { text-align: center; padding: 40px 0; }
.error { color: #dc2626; }

.panel { padding-top: 24px; }
.panel h2 {
  display: flex;
  align-items: center;
  gap: 10px;
  margin: 0 0 6px;
  font-size: 20px;
  font-weight: 650;
  text-wrap: balance;
}
.h2-icon { width: 22px; height: 22px; color: #4f46e5; flex: none; }
.note { margin: 0 0 20px; font-size: 14px; color: #64748b; }

.chart { width: 100%; height: 400px; }
.pie { height: 340px; }
.grid2 { display: grid; grid-template-columns: 1fr 1fr; gap: 32px; }
.grid2 h3 { font-size: 15px; font-weight: 600; color: #0f172a; margin: 0 0 12px; }

table { width: 100%; border-collapse: collapse; margin-top: 16px; font-size: 14px; }
th, td { text-align: left; padding: 10px 12px; border-bottom: 1px solid #eef2f7; }
th { color: #64748b; font-weight: 500; font-size: 13px; }
tbody tr:hover { background: #f1f5f9; }
.rank { color: #64748b; width: 50px; }
.rate { font-weight: 600; color: #4f46e5; }

.insights { display: grid; gap: 0; }
.insight { padding: 20px 0; border-bottom: 1px solid #e2e8f0; max-width: 72ch; }
.insight:last-child { border-bottom: none; }
.insight h3 { margin: 0 0 8px; font-size: 17px; font-weight: 650; color: #0f172a; }
.insight p { margin: 0; color: #475569; font-size: 15px; }

.footer { border-top: 1px solid #e2e8f0; padding: 24px 32px 40px; color: #64748b; font-size: 13px; }
.footer p { margin: 4px 0; }
.muted { opacity: 0.85; }

@media (max-width: 800px) {
  .topbar-inner { height: auto; padding: 12px 16px; flex-direction: column; align-items: flex-start; gap: 8px; }
  .main { padding: 24px 16px 40px; }
  .grid2 { grid-template-columns: 1fr; }
  .stats { gap: 28px; }
  .hero-visual { display: none; }
}
</style>
