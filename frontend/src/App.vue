<script setup>
// SkillRadar 前端：报告式页面（Top10 / 大小厂对比 / 门槛分布 / 洞察 / 脚注）
import { ref, onMounted, nextTick } from 'vue'
import * as echarts from 'echarts'

const API = import.meta.env.VITE_API_BASE || 'http://127.0.0.1:8000'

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

// 核心结论（来自 notes/insights.md，写死在前端）
const insights = [
  {
    title: 'Python 是入场券，沟通能力才是天花板',
    text: '沟通能力出现在 39.4% 的岗位，是 Python（18.1%）的两倍多——技术栈决定能否进面试，软技能决定能否留下。',
  },
  {
    title: '大厂买「工程底子」，小厂买「抗压与责任心」',
    text: 'Redis、分布式系统、数据结构只进大厂前十；抗压、责任心、团队协作只进小厂前十——两者要的人根本不同。',
  },
  {
    title: '「精通」是少数派要求，「熟悉」才是主战场',
    text: '门槛里「熟悉」占 73%，「精通」只占 7.6%——与其焦虑精通，不如把常用技能做到熟悉且讲得清。',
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
        barMaxWidth: 18,
        itemStyle: { color, borderRadius: [0, 4, 4, 0] },
        label: { show: true, position: 'right', formatter: `{c}${unit}` },
      },
    ],
  })
}

function render() {
  hbar(topEl.value, top.value.map((s) => s.name), top.value.map((s) => s.count), '#4f46e5', '出现岗位数')
  hbar(bigEl.value, big.value.map((s) => s.name), big.value.map((s) => +(s.rate * 100).toFixed(1)), '#f43f5e', '出现率', '%')
  hbar(smallEl.value, small.value.map((s) => s.name), small.value.map((s) => +(s.rate * 100).toFixed(1)), '#10b981', '出现率', '%')

  const c = init(levelEl.value)
  if (c) {
    c.setOption({
      color: ['#4f46e5', '#3b82f6', '#06b6d4', '#94a3b8', '#cbd5e1'],
      tooltip: { trigger: 'item', formatter: '{b}: {c}（{d}%）' },
      legend: { bottom: 0 },
      series: [
        {
          type: 'pie',
          radius: ['42%', '68%'],
          center: ['50%', '44%'],
          data: levelDist.value.map((d) => ({ name: d.level, value: d.count })),
          label: { formatter: '{b}\n{d}%' },
        },
      ],
    })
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

onMounted(load)
</script>

<template>
  <div class="page">
    <header class="hero">
      <div class="hero-inner">
        <h1>AI 岗位技能雷达</h1>
        <p class="subtitle">爬招聘 JD → LLM 抽取技能 → 统计企业到底要什么人、该学什么</p>

        <div class="kpis" v-if="meta">
          <div class="kpi"><strong>{{ meta.jobs_count }}</strong><span>条 JD</span></div>
          <div class="kpi"><strong>{{ meta.skills_count }}</strong><span>条技能</span></div>
          <div class="kpi"><strong>{{ (meta.crawled_at || '').slice(0, 7) }}</strong><span>数据快照</span></div>
        </div>

        <div class="hero-links">
          <a href="https://github.com/zbo041220-zhang/skillradar" target="_blank" rel="noopener">GitHub 仓库 ↗</a>
          <a href="https://www.nowcoder.com/jobs/fulltime/center" target="_blank" rel="noopener">数据来源 · 牛客 ↗</a>
        </div>
      </div>
    </header>

    <main class="content">
      <p v-if="loading" class="loading">加载中…</p>
      <p v-if="error" class="error">{{ error }}</p>

      <section class="card" v-show="top.length">
        <h2>技能 Top 10</h2>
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

      <section class="card" v-show="big.length || small.length">
        <h2>大厂 vs 小厂</h2>
        <p class="desc">按出现率对比（大厂 18 条 JD / 小厂 76 条 JD）</p>
        <div class="grid">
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

      <section class="card" v-show="levelDist.length">
        <h2>门槛分布</h2>
        <p class="desc">所有技能里，「了解 / 熟悉 / 精通」各占多少</p>
        <div ref="levelEl" class="chart pie"></div>
      </section>

      <section class="card">
        <h2>三个反直觉结论</h2>
        <div class="insights">
          <div class="insight" v-for="(ins, i) in insights" :key="i">
            <div class="insight-num">{{ i + 1 }}</div>
            <div>
              <h3>{{ ins.title }}</h3>
              <p>{{ ins.text }}</p>
            </div>
          </div>
        </div>
      </section>
    </main>

    <footer class="footer">
      <p v-if="meta">
        数据来源：{{ meta.source }} ｜ 样本 {{ meta.jobs_count }} 条 JD / {{ meta.skills_count }} 条技能
        ｜ 时点 {{ (meta.crawled_at || '').slice(0, 10) }}
      </p>
      <p class="muted">求职作品 · 数据为单次快照、非实时 · <a href="https://github.com/zbo041220-zhang/skillradar" target="_blank" rel="noopener">源码见 GitHub</a></p>
    </footer>
  </div>
</template>

<style>
* { box-sizing: border-box; }
body {
  margin: 0;
  font-family: -apple-system, "PingFang SC", "Microsoft YaHei", "Segoe UI", sans-serif;
  background: #f1f5f9;
  color: #1e293b;
  line-height: 1.6;
}

.hero {
  background: linear-gradient(135deg, #4f46e5 0%, #3b82f6 55%, #06b6d4 100%);
  color: #fff;
  padding: 48px 24px 40px;
}
.hero-inner { max-width: 960px; margin: 0 auto; }
.hero h1 { margin: 0 0 8px; font-size: 32px; letter-spacing: 1px; }
.subtitle { margin: 0 0 24px; opacity: 0.92; font-size: 15px; }

.kpis { display: flex; gap: 16px; flex-wrap: wrap; margin-bottom: 20px; }
.kpi {
  background: rgba(255, 255, 255, 0.16);
  border: 1px solid rgba(255, 255, 255, 0.25);
  border-radius: 10px;
  padding: 12px 20px;
  min-width: 120px;
}
.kpi strong { display: block; font-size: 26px; font-weight: 700; }
.kpi span { font-size: 13px; opacity: 0.85; }

.hero-links { display: flex; gap: 16px; flex-wrap: wrap; }
.hero-links a {
  color: #fff;
  text-decoration: none;
  background: rgba(255, 255, 255, 0.14);
  border: 1px solid rgba(255, 255, 255, 0.3);
  padding: 7px 14px;
  border-radius: 999px;
  font-size: 14px;
}
.hero-links a:hover { background: rgba(255, 255, 255, 0.26); }

.content { max-width: 960px; margin: 0 auto; padding: 24px 16px 40px; }
.loading, .error { text-align: center; padding: 32px; }
.error { color: #dc2626; }

.card {
  background: #fff;
  border-radius: 14px;
  box-shadow: 0 1px 3px rgba(15, 23, 42, 0.08), 0 4px 16px rgba(15, 23, 42, 0.04);
  padding: 24px;
  margin-bottom: 24px;
}
.card h2 {
  margin: 0 0 4px;
  font-size: 20px;
  padding-left: 12px;
  border-left: 4px solid #4f46e5;
}
.desc { color: #64748b; font-size: 13px; margin: 0 0 16px; padding-left: 16px; }

.chart { width: 100%; height: 400px; }
.pie { height: 340px; }

.grid { display: grid; grid-template-columns: 1fr 1fr; gap: 24px; }
.grid h3 { font-size: 14px; color: #475569; margin: 0 0 8px; font-weight: 600; }

table { width: 100%; border-collapse: collapse; margin-top: 8px; }
th, td { text-align: left; padding: 9px 12px; border-bottom: 1px solid #eef2f7; }
th { color: #94a3b8; font-weight: 600; font-size: 13px; }
tbody tr:hover { background: #f8fafc; }
.rank { color: #94a3b8; font-weight: 600; }
.rate { font-weight: 600; color: #4f46e5; }

.insights { display: grid; gap: 14px; }
.insight {
  display: flex;
  gap: 14px;
  background: #f8fafc;
  border: 1px solid #eef2f7;
  border-radius: 12px;
  padding: 16px;
}
.insight-num {
  flex: none;
  width: 30px;
  height: 30px;
  border-radius: 50%;
  background: linear-gradient(135deg, #4f46e5, #06b6d4);
  color: #fff;
  display: flex;
  align-items: center;
  justify-content: center;
  font-weight: 700;
}
.insight h3 { margin: 0 0 6px; font-size: 16px; }
.insight p { margin: 0; color: #475569; font-size: 14px; }

.footer {
  text-align: center;
  padding: 28px 16px 48px;
  color: #64748b;
  font-size: 13px;
}
.footer p { margin: 4px 0; }
.footer a { color: #4f46e5; text-decoration: none; }
.muted { opacity: 0.7; }

@media (max-width: 700px) {
  .grid { grid-template-columns: 1fr; }
  .hero h1 { font-size: 26px; }
}
</style>
