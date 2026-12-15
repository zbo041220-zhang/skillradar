<script setup>
// SkillRadar 前端：对齐 ihr.itasaas.com（Arco 风格）视觉语言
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
    title: 'Python 是 AI / 开发的绝对底座',
    text: '整体 18.1% 的岗位要求 Python，大厂更是高达 38.9%（近四成）。它是模型训练、后端开发、工具链的通用语言。',
  },
  {
    title: '大厂要「AI 深度 + 工程基建」，小厂要「通用语言 + Agent」',
    text: '大厂前十有 PyTorch、TensorFlow、Transformer（AI 深度）和 Redis、分布式系统、数据结构（工程底子）；小厂前十是 Python、C++、Linux、Agent（通用能力）。',
  },
  {
    title: '市场要的是「熟悉」，不是「精通」',
    text: '门槛里「熟悉」占 68.9%、「了解」20.2%、「精通」只占 10.6%。大多数岗位要的是「会用且能讲清」，不是专家级。',
  },
]

// 技能 → 学习网站（Top10 全部指向菜鸟教程 runoob.com；其余走搜索兜底）
const LEARN_LINKS = {
  Python: 'https://www.runoob.com/python3/python3-tutorial.html',
  'C++': 'https://www.runoob.com/cplusplus/cpp-tutorial.html',
  'C/C++': 'https://www.runoob.com/cplusplus/cpp-tutorial.html',
  Java: 'https://www.runoob.com/java/java-tutorial.html',
  JavaScript: 'https://www.runoob.com/js/js-tutorial.html',
  TypeScript: 'https://www.runoob.com/typescript/ts-tutorial.html',
  Linux: 'https://www.runoob.com/linux/linux-tutorial.html',
  数据分析: 'https://www.runoob.com/pandas/pandas-tutorial.html',
  Agent: 'https://www.runoob.com/ai-agent/ai-agent-tutorial.html',
  数据结构与算法: 'https://www.runoob.com/data-structures/data-structures-tutorial.html',
  数据结构: 'https://www.runoob.com/data-structures/data-structures-tutorial.html',
  算法: 'https://www.runoob.com/data-structures/data-structures-tutorial.html',
  Golang: 'https://www.runoob.com/go/go-tutorial.html',
  Redis: 'https://www.runoob.com/redis/redis-tutorial.html',
}

function learnUrl(name) {
  return LEARN_LINKS[name] || `https://cn.bing.com/search?q=${encodeURIComponent(name + ' 教程')}`
}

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
        label: { show: true, position: 'right', formatter: `{c}${unit}`, color: '#4E5969' },
      },
    ],
  })
  c.off('click')
  c.on('click', (p) => {
    if (p && p.name) window.open(learnUrl(p.name), '_blank')
  })
}

function render() {
  hbar(topEl.value, top.value.map((s) => s.name), top.value.map((s) => s.count), '#165DFF', '出现岗位数')
  hbar(bigEl.value, big.value.map((s) => s.name), big.value.map((s) => +(s.rate * 100).toFixed(1)), '#165DFF', '出现率', '%')
  hbar(smallEl.value, small.value.map((s) => s.name), small.value.map((s) => +(s.rate * 100).toFixed(1)), '#7425FF', '出现率', '%')

  const c = init(levelEl.value)
  if (c) {
    c.setOption({
      color: ['#165DFF', '#4E8BFF', '#83B4FF', '#B7D3FF', '#DCE8FF'],
      tooltip: { trigger: 'item', formatter: '{b}: {c}（{d}%）' },
      legend: { bottom: 0, textStyle: { color: '#4E5969' } },
      series: [
        {
          type: 'pie',
          radius: ['42%', '68%'],
          center: ['50%', '44%'],
          data: levelDist.value.map((d) => ({ name: d.level, value: d.count })),
          label: { formatter: '{b}\n{d}%', color: '#4E5969' },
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
    <!-- 白色吸顶导航 -->
    <header class="nav">
      <div class="nav-inner">
        <a class="logo" href="#" @click.prevent="active = 'top'">
          <span class="logo-mark"></span>
          <span>AI 岗位技能雷达</span>
        </a>
        <nav class="menu">
          <button
            v-for="t in tabs"
            :key="t.key"
            :class="{ active: active === t.key }"
            @click="active = t.key"
          >{{ t.label }}</button>
        </nav>
        <a class="nav-cta" href="https://github.com/zbo041220-zhang/skillradar" target="_blank" rel="noopener">GitHub ↗</a>
      </div>
    </header>

    <!-- Hero -->
    <section class="hero">
      <div class="hero-inner">
        <div class="hero-text">
          <h1>用招聘数据，读懂<br /><span class="grad">企业到底要什么人</span></h1>
          <p class="hero-sub">AI 岗位技能雷达 · 招聘 JD 数据快照</p>
          <p class="hero-desc">
            爬取真实招聘 JD，用 LLM 抽取并归类技能要求，统计哪些技能在被企业要求、大厂和小厂要的有什么不同。
          </p>
          <div class="hero-btns">
            <button class="btn-primary" @click="active = 'top'">查看技能榜</button>
            <button class="btn-ghost" @click="active = 'insights'">看结论</button>
          </div>
          <div class="hero-stats" v-if="meta">
            <div><strong>{{ meta.jobs_count }}</strong><span>条 JD</span></div>
            <div><strong>{{ meta.skills_count }}</strong><span>条技能</span></div>
            <div><strong>{{ (meta.crawled_at || '').slice(0, 10) }}</strong><span>数据快照</span></div>
          </div>
        </div>

        <div class="hero-visual">
          <svg class="radar" viewBox="0 0 240 240" fill="none" aria-hidden="true">
            <defs>
              <linearGradient id="sweep" x1="0" y1="0" x2="1" y2="1">
                <stop offset="0%" stop-color="#165DFF" stop-opacity="0.3" />
                <stop offset="100%" stop-color="#165DFF" stop-opacity="0" />
              </linearGradient>
              <linearGradient id="ring" x1="0" y1="0" x2="1" y2="1">
                <stop offset="0%" stop-color="#29A1FF" />
                <stop offset="100%" stop-color="#7425FF" />
              </linearGradient>
            </defs>
            <circle cx="120" cy="120" r="100" stroke="#DCE8FF" stroke-width="1.5" />
            <circle cx="120" cy="120" r="70" stroke="#DCE8FF" stroke-width="1.5" />
            <circle cx="120" cy="120" r="40" stroke="url(#ring)" stroke-width="1.5" opacity="0.6" />
            <line x1="120" y1="20" x2="120" y2="220" stroke="#E8EEF7" stroke-width="1" />
            <line x1="20" y1="120" x2="220" y2="120" stroke="#E8EEF7" stroke-width="1" />
            <line x1="49" y1="49" x2="191" y2="191" stroke="#E8EEF7" stroke-width="1" />
            <line x1="191" y1="49" x2="49" y2="191" stroke="#E8EEF7" stroke-width="1" />
            <path d="M120,120 L120,20 A100,100 0 0,1 201,70 Z" fill="url(#sweep)" />
            <circle cx="150" cy="80" r="5" fill="#165DFF" />
            <circle cx="88" cy="146" r="4" fill="#7425FF" />
            <circle cx="168" cy="152" r="4" fill="#29A1FF" />
            <circle cx="100" cy="78" r="3" fill="#165DFF" opacity="0.8" />
            <circle cx="142" cy="186" r="3" fill="#7425FF" opacity="0.7" />
          </svg>
        </div>
      </div>
    </section>

    <!-- 内容区 -->
    <main class="content">
      <p v-if="loading" class="loading">加载中…</p>
      <p v-if="error" class="error">{{ error }}</p>

      <section v-show="active === 'top'" class="panel">
        <h2 class="main-title">技能 <span>Top 10</span></h2>
        <div class="card">
          <div ref="topEl" class="chart"></div>
          <table>
            <thead>
              <tr><th>#</th><th>技能</th><th>出现岗位数</th><th>出现率</th></tr>
            </thead>
            <tbody>
              <tr v-for="(s, i) in top" :key="s.name">
                <td class="rank">{{ i + 1 }}</td>
                <td><a :href="learnUrl(s.name)" target="_blank" rel="noopener" class="skill-link">{{ s.name }} ↗</a></td>
                <td>{{ s.count }}</td>
                <td class="rate">{{ (s.rate * 100).toFixed(1) }}%</td>
              </tr>
            </tbody>
          </table>
        </div>
      </section>

      <section v-show="active === 'compare'" class="panel">
        <h2 class="main-title">大厂 <span>vs 小厂</span></h2>
        <p class="main-v-title">按出现率对比（大厂 18 条 JD / 小厂 76 条 JD）</p>
        <div class="grid2">
          <div class="card">
            <h3>大厂 Top 10</h3>
            <div ref="bigEl" class="chart"></div>
          </div>
          <div class="card">
            <h3>小厂 Top 10</h3>
            <div ref="smallEl" class="chart"></div>
          </div>
        </div>
      </section>

      <section v-show="active === 'level'" class="panel">
        <h2 class="main-title">门槛 <span>分布</span></h2>
        <p class="main-v-title">所有技能里，「了解 / 熟悉 / 精通」各占多少</p>
        <div class="card">
          <div ref="levelEl" class="chart pie"></div>
        </div>
      </section>

      <section v-show="active === 'insights'" class="panel">
        <h2 class="main-title">三个 <span>反直觉结论</span></h2>
        <div class="insight-grid">
          <div class="insight" v-for="(ins, i) in insights" :key="ins.title">
            <div class="insight-num">{{ i + 1 }}</div>
            <h3>{{ ins.title }}</h3>
            <p>{{ ins.text }}</p>
          </div>
        </div>
      </section>
    </main>

    <!-- CTA -->
    <section class="cta">
      <div class="cta-inner">
        <h2>让「该学什么」有数据依据</h2>
        <p>单次招聘快照，看清企业真实需求结构。</p>
        <a class="btn-primary" href="https://github.com/zbo041220-zhang/skillradar" target="_blank" rel="noopener">查看源码</a>
      </div>
    </section>

    <footer class="footer">
      <p v-if="meta">
        数据来源：{{ meta.source }} ｜ 样本 {{ meta.jobs_count }} 条 JD / {{ meta.skills_count }} 条技能 ｜ 时点 {{ (meta.crawled_at || '').slice(0, 10) }}
      </p>
      <p class="muted">单次快照、非实时 · <a href="https://github.com/zbo041220-zhang/skillradar" target="_blank" rel="noopener">源码见 GitHub</a></p>
    </footer>
  </div>
</template>

<style>
* { box-sizing: border-box; }
:root {
  --primary: #165DFF;
  --violet: #7425FF;
  --text: #1D2129;
  --text-2: #4E5969;
  --bg: #F7F9FC;
  --border: #E8EEF7;
}
body {
  margin: 0;
  font-family: "PingFang SC", "Roboto", -apple-system, "Segoe UI", "Microsoft YaHei", "Helvetica Neue", Arial, sans-serif;
  background: #fff;
  color: var(--text);
  line-height: 1.7;
}
a { color: var(--primary); text-decoration: none; }
a:hover { text-decoration: underline; }
a:focus-visible { outline: 2px solid var(--primary); outline-offset: 2px; border-radius: 4px; }

.app { min-height: 100vh; display: flex; flex-direction: column; }

.grad {
  background: linear-gradient(90deg, #29A1FF 2.4%, #0033FF 44.71%, #6562FF 78.37%, #9665FF 99.04%);
  -webkit-background-clip: text;
  background-clip: text;
  color: transparent;
}

/* 导航 */
.nav {
  position: sticky;
  top: 0;
  z-index: 50;
  background: #fff;
  box-shadow: 0 2px 12px rgba(15, 23, 42, 0.06);
}
.nav-inner {
  display: flex;
  align-items: center;
  gap: 24px;
  height: 64px;
  max-width: 1200px;
  margin: 0 auto;
  padding: 0 24px;
}
.logo {
  display: flex;
  align-items: center;
  gap: 10px;
  font-weight: 700;
  font-size: 17px;
  color: var(--text);
  white-space: nowrap;
}
.logo-mark {
  width: 22px;
  height: 22px;
  border-radius: 6px;
  background: linear-gradient(135deg, #1C60FF 0%, #7425FF 100%);
}
.menu { display: flex; gap: 4px; margin-left: 8px; flex: 1; flex-wrap: wrap; }
.menu button {
  background: none;
  border: none;
  font: inherit;
  font-size: 15px;
  color: var(--text-2);
  padding: 8px 14px;
  border-radius: 8px;
  cursor: pointer;
  transition: color 0.15s, background 0.15s;
}
.menu button:hover { color: var(--primary); background: #F2F6FF; }
.menu button.active { color: var(--primary); background: #EDF3FF; font-weight: 600; }
.nav-cta {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  line-height: 1;
  background: linear-gradient(90deg, #1C60FF 0%, #7425FF 100%);
  color: #fff;
  padding: 10px 18px;
  border-radius: 8px;
  font-size: 14px;
  font-weight: 600;
  white-space: nowrap;
}
.nav-cta:hover { text-decoration: none; opacity: 0.9; }

/* Hero */
.hero {
  background: linear-gradient(180deg, #EAF2FF 0%, #F7F9FC 100%);
  padding: 64px 0 72px;
}
.hero-inner {
  display: flex;
  align-items: center;
  gap: 48px;
  max-width: 1200px;
  margin: 0 auto;
  padding: 0 24px;
}
.hero-text { flex: 1; min-width: 0; }
.hero-text h1 {
  margin: 0 0 16px;
  font-size: clamp(30px, 4.5vw, 46px);
  line-height: 1.3;
  font-weight: 700;
  letter-spacing: -0.01em;
  text-wrap: balance;
}
.hero-sub { margin: 0 0 14px; font-size: 15px; color: var(--primary); font-weight: 600; letter-spacing: 0.5px; }
.hero-desc { margin: 0 0 28px; font-size: 16px; color: var(--text-2); max-width: 56ch; text-wrap: pretty; }
.hero-btns { display: flex; gap: 16px; flex-wrap: wrap; margin-bottom: 32px; }
.btn-primary {
  display: inline-block;
  border: none;
  cursor: pointer;
  background: linear-gradient(90deg, #1C60FF 0%, #7425FF 100%);
  color: #fff;
  font: inherit;
  font-size: 15px;
  font-weight: 600;
  padding: 11px 26px;
  border-radius: 8px;
}
.btn-primary:hover { text-decoration: none; opacity: 0.92; }
.btn-ghost {
  display: inline-block;
  border: 1px solid var(--border);
  background: #fff;
  color: var(--text);
  font: inherit;
  font-size: 15px;
  font-weight: 500;
  padding: 11px 26px;
  border-radius: 8px;
  cursor: pointer;
}
.btn-ghost:hover { text-decoration: none; border-color: var(--primary); color: var(--primary); }

.hero-stats { display: flex; gap: 40px; flex-wrap: wrap; }
.hero-stats strong { display: block; font-size: 26px; font-weight: 700; color: var(--text); line-height: 1.2; }
.hero-stats span { font-size: 13px; color: var(--text-2); }

.hero-visual { flex: none; width: 280px; height: 280px; }
.radar { width: 100%; height: 100%; }

/* 内容 */
.content { max-width: 1200px; margin: 0 auto; width: 100%; padding: 56px 24px 32px; }
.loading, .error { text-align: center; padding: 40px 0; }
.error { color: #dc2626; }

.main-title {
  margin: 0 0 8px;
  text-align: center;
  font-size: 30px;
  font-weight: 600;
  letter-spacing: 0.5px;
}
.main-title span { color: var(--primary); }
.main-v-title {
  text-align: center;
  color: var(--text-2);
  font-size: 15px;
  margin: 0 auto 32px;
  max-width: 60ch;
}

.card {
  background: #fff;
  border-radius: 16px;
  box-shadow: 0 4px 14px rgba(0, 0, 0, 0.06);
  padding: 24px;
  border: 1px solid #F0F3F9;
}
.chart { width: 100%; height: 400px; }
.pie { height: 340px; }
.grid2 { display: grid; grid-template-columns: 1fr 1fr; gap: 24px; margin-top: 32px; }
.grid2 h3 { font-size: 16px; font-weight: 600; color: var(--text); margin: 0 0 8px; }

table { width: 100%; border-collapse: collapse; margin-top: 12px; font-size: 14px; }
th, td { text-align: left; padding: 11px 12px; border-bottom: 1px solid #F0F3F9; }
th { color: #86909C; font-weight: 500; font-size: 13px; }
tbody tr:hover { background: #F7F9FC; }
.rank { color: #86909C; width: 50px; }
.rate { font-weight: 600; color: var(--primary); }
.skill-link { color: var(--text); text-decoration: none; border-bottom: 1px dashed #c7d2fe; cursor: pointer; }
.skill-link:hover { color: var(--primary); border-bottom-color: var(--primary); text-decoration: none; }

.insight-grid { display: grid; grid-template-columns: repeat(3, 1fr); gap: 20px; margin-top: 32px; }
.insight {
  background: #fff;
  border: 1px solid #F0F3F9;
  border-radius: 16px;
  box-shadow: 0 4px 14px rgba(0, 0, 0, 0.06);
  padding: 24px;
}
.insight-num {
  width: 34px;
  height: 34px;
  border-radius: 8px;
  background: linear-gradient(135deg, #1C60FF 0%, #7425FF 100%);
  color: #fff;
  font-weight: 700;
  display: flex;
  align-items: center;
  justify-content: center;
  margin-bottom: 14px;
}
.insight h3 { margin: 0 0 10px; font-size: 16px; font-weight: 650; color: var(--text); }
.insight p { margin: 0; color: var(--text-2); font-size: 14px; }

/* CTA */
.cta {
  background: linear-gradient(90deg, #1C60FF 0%, #7425FF 100%);
  color: #fff;
  padding: 56px 24px;
  margin-top: 24px;
}
.cta-inner { max-width: 1200px; margin: 0 auto; text-align: center; }
.cta h2 { margin: 0 0 10px; font-size: 28px; font-weight: 700; }
.cta p { margin: 0 0 24px; opacity: 0.9; }
.cta .btn-primary { background: #fff; color: var(--primary); }
.cta .btn-primary:hover { background: #F2F6FF; }

.footer {
  background: #fff;
  border-top: 1px solid var(--border);
  padding: 24px;
  color: var(--text-2);
  font-size: 13px;
  text-align: center;
}
.footer p { margin: 4px 0; }
.muted { opacity: 0.85; }

@media (max-width: 900px) {
  .hero-inner { flex-direction: column; text-align: center; }
  .hero-desc { margin-left: auto; margin-right: auto; }
  .hero-btns, .hero-stats { justify-content: center; }
  .hero-visual { width: 220px; height: 220px; }
  .nav-inner { flex-wrap: wrap; height: auto; padding: 12px 16px; gap: 12px; }
  .menu { order: 3; width: 100%; }
  .grid2 { grid-template-columns: 1fr; }
  .insight-grid { grid-template-columns: 1fr; }
  .content { padding: 32px 16px 24px; }
  .main-title { font-size: 24px; }
}
</style>
