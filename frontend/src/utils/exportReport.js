import pptxgen from 'pptxgenjs'
import * as XLSX from 'xlsx'
import { saveAs } from 'file-saver'
import LogoUrl from '../assets/illuminis_logo.png'

const BRAND_BLUE = '1B2A4A'
const COVER_BG = 'F1F5F9'
const DARK_GRAY = '1F2937'
const MED_GRAY = '6B7280'
const LIGHT_BG = 'F9FAFB'

const CHART_PALETTE = [
  '2563EB', 'DC2626', 'D97706', '16A34A', '7C3AED',
  '0891B2', 'DB2777', 'EA580C', '4F46E5',
]

async function loadLogoBase64() {
  try {
    const resp = await fetch(LogoUrl)
    const blob = await resp.blob()
    return new Promise((resolve) => {
      const reader = new FileReader()
      reader.onloadend = () => resolve(reader.result)
      reader.onerror = () => resolve(null)
      reader.readAsDataURL(blob)
    })
  } catch {
    return null
  }
}

function addTitleBar(slide, title) {
  slide.addShape('rect', {
    x: 0, y: 0, w: '100%', h: 0.7,
    fill: { color: BRAND_BLUE },
  })
  slide.addText(title, {
    x: 0.5, y: 0.1, w: 9, h: 0.5,
    color: 'FFFFFF', fontSize: 20, bold: true, fontFace: 'Arial',
  })
}

function formatDate() {
  const now = new Date()
  const month = now.toLocaleString('en-US', { month: 'long' })
  const day = String(now.getDate()).padStart(2, '0')
  const year = now.getFullYear()
  return `${month} ${day}, ${year}`
}

export async function exportPowerPoint(result, projectName) {
  const pptx = new pptxgen()
  pptx.author = 'DataLens'
  pptx.title = `${projectName} - Data Integrity Summary`
  pptx.layout = 'LAYOUT_WIDE'

  const logoBase64 = await loadLogoBase64()
  const ratingColors = { High: '16A34A', Medium: 'D97706', Low: 'DC2626' }
  const ratingColor = ratingColors[result.overall_rating] || ratingColors.Medium

  // --- Slide 1: Title / Cover ---
  const slide1 = pptx.addSlide()
  slide1.addShape('rect', {
    x: 0, y: 0, w: '100%', h: '100%',
    fill: { color: COVER_BG },
  })
  if (logoBase64) {
    slide1.addImage({
      data: logoBase64,
      x: 9.5, y: 0.4, w: 3.2, h: 0.8,
      sizing: { type: 'contain', w: 3.2, h: 0.8 },
    })
  }
  // Vertically centered text block
  const coverStartY = 2.2
  slide1.addText(projectName, {
    x: 0.8, y: coverStartY, w: 11.5, h: 1.2,
    color: BRAND_BLUE, fontSize: 38, bold: true, fontFace: 'Arial', valign: 'middle',
  })
  slide1.addText('Data Integrity Summary', {
    x: 0.8, y: coverStartY + 1.2, w: 11.5, h: 0.7,
    color: MED_GRAY, fontSize: 24, fontFace: 'Arial', valign: 'top',
  })
  slide1.addText(formatDate(), {
    x: 0.8, y: coverStartY + 1.9, w: 11.5, h: 0.5,
    color: '94A3B8', fontSize: 16, fontFace: 'Arial', valign: 'top',
  })

  // --- Slide 2: Quality Score Overview ---
  const slide2 = pptx.addSlide()
  addTitleBar(slide2, 'Summary')

  let s2Y = 0.9
  if (result.headline) {
    slide2.addText(result.headline, {
      x: 0.5, y: s2Y, w: 12.3, h: 0.5,
      color: DARK_GRAY, fontSize: 15, bold: true, fontFace: 'Arial', valign: 'top',
    })
    s2Y += 0.9
  }
  if (result.summary) {
    slide2.addText(result.summary, {
      x: 0.5, y: s2Y, w: 12.3, h: 0.6,
      color: MED_GRAY, fontSize: 13, fontFace: 'Arial', valign: 'top',
    })
    s2Y += 0.7
  }

  const scoreMid = (s2Y + 0.3 + 7.5) / 2

  // Score circle
  slide2.addShape('ellipse', {
    x: 0.8, y: scoreMid - 1.3, w: 2.6, h: 2.6,
    fill: { color: LIGHT_BG },
    line: { color: ratingColor, width: 6 },
  })
  slide2.addText(`${result.overall_score}`, {
    x: 0.8, y: scoreMid - 1.0, w: 2.6, h: 1.2,
    color: ratingColor, fontSize: 40, bold: true, fontFace: 'Arial', align: 'center', valign: 'bottom',
  })
  slide2.addText('/ 100', {
    x: 0.8, y: scoreMid + 0.2, w: 2.6, h: 0.6,
    color: MED_GRAY, fontSize: 15, fontFace: 'Arial', align: 'center', valign: 'top',
  })
  slide2.addText(`${result.overall_rating} Quality`, {
    x: 0.8, y: scoreMid + 1.5, w: 2.6, h: 0.5,
    color: ratingColor, fontSize: 15, bold: true, fontFace: 'Arial', align: 'center', valign: 'middle',
  })

  // KPI cards
  const stats = [
    { label: 'Records Analyzed', value: result.total_records?.toLocaleString() || '0' },
    { label: 'Issues Found', value: result.total_issues?.toLocaleString() || '0' },
    { label: 'Critical Issues', value: String(result.critical_issues || 0) },
    { label: 'Pass Rate', value: `${result.pass_rate || 0}%` },
    { label: 'Duration', value: `${result.duration_seconds || 0}s` },
  ]
  const cardsStartY = scoreMid - 1.3
  stats.forEach((s, i) => {
    const x = 4.2 + (i % 3) * 3.0
    const y = cardsStartY + Math.floor(i / 3) * 1.8

    // Drop shadow (subtle, close offset)
    slide2.addShape('rect', {
      x: x + 0.03, y: y + 0.03, w: 2.65, h: 1.45,
      fill: { color: 'EBEBEB', transparency: 50 },
      rectRadius: 0.45,
    })
    // Card
    slide2.addShape('rect', {
      x, y, w: 2.6, h: 1.4,
      fill: { color: 'FFFFFF' },
      line: { color: 'CBD5E1', width: 0.75 },
      rectRadius: 0.4,
    })
    slide2.addText(s.value, {
      x, y: y + 0.1, w: 2.6, h: 0.8,
      color: DARK_GRAY, fontSize: 24, bold: true, fontFace: 'Arial', align: 'center', valign: 'middle',
    })
    slide2.addText(s.label, {
      x, y: y + 0.9, w: 2.6, h: 0.4,
      color: MED_GRAY, fontSize: 11, fontFace: 'Arial', align: 'center', valign: 'middle',
    })
  })

  // --- Slide 3: Anomaly Type Breakdown ---
  const anomalies = result.anomaly_breakdown || []
  if (anomalies.length > 0) {
    const slide3 = pptx.addSlide()
    addTitleBar(slide3, 'Anomaly Type Breakdown')

    // Per-bar colors: one series per data point
    const anomalyChartData = anomalies.map((a, i) => ({
      name: a.type,
      labels: anomalies.map(x => x.type),
      values: anomalies.map((x, j) => j === i ? x.count : null),
    }))

    slide3.addChart(pptx.charts.BAR, anomalyChartData, {
      x: 0.3, y: 1.0, w: 5.8, h: 6.2,
      barDir: 'bar',
      barGrouping: 'stacked',
      chartColors: CHART_PALETTE.slice(0, anomalies.length),
      showValue: true,
      valueFontSize: 9,
      catAxisLabelFontSize: 10,
      valAxisLabelFontSize: 9,
      showLegend: false,
      catGridLine: { style: 'none' },
      valGridLine: { color: 'E5E7EB', width: 0.5 },
    })

    // Table on right
    const tableRows = [
      [
        { text: 'Type', options: { bold: true, color: MED_GRAY, fontSize: 12, fill: { color: LIGHT_BG } } },
        { text: 'Count', options: { bold: true, color: MED_GRAY, fontSize: 12, fill: { color: LIGHT_BG }, align: 'right' } },
        { text: '%', options: { bold: true, color: MED_GRAY, fontSize: 12, fill: { color: LIGHT_BG }, align: 'right' } },
        { text: 'Severity', options: { bold: true, color: MED_GRAY, fontSize: 12, fill: { color: LIGHT_BG }, align: 'right' } },
      ],
      ...anomalies.map((a) => [
        { text: a.type, options: { fontSize: 12, color: DARK_GRAY } },
        { text: String(a.count), options: { fontSize: 12, color: DARK_GRAY, align: 'right' } },
        { text: `${a.percentage}%`, options: { fontSize: 12, color: DARK_GRAY, align: 'right' } },
        { text: a.severity, options: { fontSize: 12, color: ratingColors[a.severity] || MED_GRAY, bold: true, align: 'right' } },
      ]),
    ]

    slide3.addTable(tableRows, {
      x: 6.3, y: 1.1, w: 6.5,
      border: { type: 'solid', pt: 0.5, color: 'E5E7EB' },
      colW: [2.2, 1.2, 1.2, 1.9],
      rowH: 0.45,
      fontFace: 'Arial',
    })
  }

  // --- Slide 4: Category Quality Scores ---
  const categories = result.category_scores || []
  if (categories.length > 0) {
    const slide4 = pptx.addSlide()
    addTitleBar(slide4, 'Data Category Quality')

    // Per-bar colors: one series per data point
    const catChartData = categories.map((c, i) => ({
      name: c.category,
      labels: categories.map(x => x.category.length > 15 ? x.category.slice(0, 15) + '...' : x.category),
      values: categories.map((x, j) => j === i ? x.score : null),
    }))

    slide4.addChart(pptx.charts.BAR, catChartData, {
      x: 0.3, y: 1.0, w: 5.8, h: 6.2,
      barDir: 'col',
      barGrouping: 'stacked',
      chartColors: CHART_PALETTE.slice(0, categories.length),
      showValue: true,
      valueFontSize: 9,
      catAxisLabelFontSize: 8,
      valAxisLabelFontSize: 9,
      valAxisMaxVal: 100,
      valAxisMinVal: 0,
      showLegend: false,
      catGridLine: { style: 'none' },
      valGridLine: { color: 'E5E7EB', width: 0.5 },
    })

    // Table on right
    const tableRows = [
      [
        { text: 'Category', options: { bold: true, color: MED_GRAY, fontSize: 12, fill: { color: LIGHT_BG } } },
        { text: 'Score', options: { bold: true, color: MED_GRAY, fontSize: 12, fill: { color: LIGHT_BG }, align: 'right' } },
        { text: 'Issues', options: { bold: true, color: MED_GRAY, fontSize: 12, fill: { color: LIGHT_BG }, align: 'right' } },
        { text: 'Trend', options: { bold: true, color: MED_GRAY, fontSize: 12, fill: { color: LIGHT_BG }, align: 'right' } },
      ],
      ...categories.map((c) => [
        { text: c.category, options: { fontSize: 12, color: DARK_GRAY } },
        { text: String(c.score), options: { fontSize: 12, color: ratingColors[c.rating] || MED_GRAY, bold: true, align: 'right' } },
        { text: String(c.issue_count), options: { fontSize: 12, color: DARK_GRAY, align: 'right' } },
        { text: c.trend === 'improving' ? 'Improving' : 'Declining', options: { fontSize: 12, color: c.trend === 'improving' ? '16A34A' : 'DC2626', align: 'right' } },
      ]),
    ]

    slide4.addTable(tableRows, {
      x: 6.3, y: 1.1, w: 6.5,
      border: { type: 'solid', pt: 0.5, color: 'E5E7EB' },
      colW: [2.5, 1.0, 1.0, 2.0],
      rowH: 0.45,
      fontFace: 'Arial',
    })
  }

  // --- Slide 5: Key Takeaways ---
  const takeaways = result.key_takeaways || []
  if (takeaways.length > 0) {
    const slide5 = pptx.addSlide()
    addTitleBar(slide5, 'Key Takeaways')
    const startY = 1.1
    takeaways.forEach((item, i) => {
      const y = startY + i * 0.7
      slide5.addText(`${i + 1}.`, {
        x: 0.5, y, w: 0.4, h: 0.5,
        color: BRAND_BLUE, fontSize: 16, bold: true, fontFace: 'Arial', valign: 'middle',
      })
      slide5.addText(item, {
        x: 1.0, y, w: 11.5, h: 0.5,
        color: DARK_GRAY, fontSize: 16, fontFace: 'Arial', valign: 'middle',
      })
    })
  }

  // --- Slide 6: Recommendations ---
  const recommendations = result.recommendations || []
  if (recommendations.length > 0) {
    const slide6 = pptx.addSlide()
    addTitleBar(slide6, 'Recommendations')
    const startY = 1.1
    recommendations.forEach((item, i) => {
      const y = startY + i * 0.7
      slide6.addText(`${i + 1}.`, {
        x: 0.5, y, w: 0.4, h: 0.5,
        color: BRAND_BLUE, fontSize: 16, bold: true, fontFace: 'Arial', valign: 'middle',
      })
      slide6.addText(item, {
        x: 1.0, y, w: 11.5, h: 0.5,
        color: DARK_GRAY, fontSize: 16, fontFace: 'Arial', valign: 'middle',
      })
    })
  }

  pptx.writeFile({ fileName: `${projectName} - Data Integrity Summary.pptx` })
}

export function exportIssuesToExcel(issues, projectName) {
  const data = issues.map((issue) => ({
    Severity: issue.severity,
    Category: issue.category,
    'Anomaly Type': issue.anomaly_type,
    Column: issue.column_name,
    'Row Range': issue.row_range,
    Description: issue.description,
    Recommendation: issue.recommendation,
  }))

  const ws = XLSX.utils.json_to_sheet(data)

  // Auto-size columns
  const colWidths = Object.keys(data[0] || {}).map((key) => {
    const maxLen = Math.max(
      key.length,
      ...data.map((row) => String(row[key] || '').length)
    )
    return { wch: Math.min(maxLen + 2, 60) }
  })
  ws['!cols'] = colWidths

  const wb = XLSX.utils.book_new()
  XLSX.utils.book_append_sheet(wb, ws, 'Issues')

  const buf = XLSX.write(wb, { bookType: 'xlsx', type: 'array' })
  const blob = new Blob([buf], { type: 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet' })
  saveAs(blob, `${projectName} - Issues.xlsx`)
}
