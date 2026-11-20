
/**
 * Analytics Dashboard Charts
 *
 * Supports:
 * - REAL, SYNTHETIC and ALL feedback filtering
 * - Sentiment distribution
 * - Daily and weekly sentiment trends
 * - Aspect-based sentiment analysis
 * - Keyword frequency analysis
 *
 * Chart.js 4.x
 */

let sentimentDonutChart = null;
let trendLineChart = null;
let facultyBarChart = null;
let aspectChart = null;
let keywordsBarChart = null;

const COLORS = {
  positive: '#7DD3A8',
  positiveHover: '#68C395',
  neutral: '#FDE08B',
  neutralHover: '#F7D067',
  negative: '#F8A5A5',
  negativeHover: '#F38B8B',
  primary: '#6C8EF5',
  accent: '#A78BFA',
  text: '#1F2937',
  muted: '#6B7280',
  grid: '#E5E7EB',
};


// =====================================================
// DATA SOURCE FILTER
// =====================================================

function getSelectedDataSource() {

  const params = new URLSearchParams(
    window.location.search
  );

  let source = params.get('data_source') || 'REAL';

  source = source.toUpperCase();

  if (!['REAL', 'SYNTHETIC', 'ALL'].includes(source)) {
    source = 'REAL';
  }

  return source;
}


// =====================================================
// API URL HELPER
// =====================================================

function buildApiUrl(endpoint, extraParams = {}) {

  const url = new URL(endpoint, window.location.origin);

  url.searchParams.set(
    'data_source',
    getSelectedDataSource()
  );

  Object.entries(extraParams).forEach(([key, value]) => {
    url.searchParams.set(key, String(value));
  });

  return url.toString();
}


// =====================================================
// FETCH HELPER
// =====================================================

async function fetchChartData(url) {

  const response = await fetch(url);

  if (!response.ok) {
    throw new Error(
      `API request failed: ${response.status}`
    );
  }

  return response.json();
}


// =====================================================
// INITIALIZE DASHBOARD CHARTS
// =====================================================

document.addEventListener('DOMContentLoaded', () => {

  initDonutChart();
  initTrendChart('daily');
  initAspectChart();
  initKeywordsChart();

  // Daily / weekly toggle
  const intervalRadios = document.querySelectorAll(
    'input[name="trend-interval"]'
  );

  intervalRadios.forEach(radio => {

    radio.addEventListener('change', (event) => {
      initTrendChart(event.target.value);
    });

  });

});


// =====================================================
// 1. SENTIMENT DONUT CHART
// =====================================================

function initDonutChart() {

  const canvas = document.getElementById(
    'sentimentDonut'
  );

  if (!canvas) return;

  const pos = parseInt(
    canvas.dataset.pos || '0', 10
  );

  const neu = parseInt(
    canvas.dataset.neu || '0', 10
  );

  const neg = parseInt(
    canvas.dataset.neg || '0', 10
  );

  const ctx = canvas.getContext('2d');

  if (sentimentDonutChart) {
    sentimentDonutChart.destroy();
  }

  sentimentDonutChart = new Chart(ctx, {

    type: 'doughnut',

    data: {

      labels: [
        'Positive',
        'Neutral',
        'Negative'
      ],

      datasets: [{

        data: [pos, neu, neg],

        backgroundColor: [
          COLORS.positive,
          COLORS.neutral,
          COLORS.negative
        ],

        hoverBackgroundColor: [
          COLORS.positiveHover,
          COLORS.neutralHover,
          COLORS.negativeHover
        ],

        borderWidth: 2,
        borderColor: '#FFFFFF'

      }]

    },

    options: {

      responsive: true,
      maintainAspectRatio: false,
      cutout: '72%',

      plugins: {

        legend: {

          position: 'bottom',

          labels: {
            boxWidth: 12,
            font: {
              family: 'Inter',
              size: 12
            }
          }

        }

      }

    }

  });

}


// =====================================================
// 2. SENTIMENT TREND CHART
// =====================================================

async function initTrendChart(interval = 'daily') {

  const canvas = document.getElementById(
    'trendLine'
  );

  if (!canvas) return;

  try {

    const url = buildApiUrl('/api/trends', {
      interval: interval,
      days: 90
    });

    const data = await fetchChartData(url);

    const ctx = canvas.getContext('2d');

    if (trendLineChart) {
      trendLineChart.destroy();
    }

    trendLineChart = new Chart(ctx, {

      type: 'line',

      data: {

        labels: data.labels || [],

        datasets: [

          {
            label: 'Positive',
            data: data.positive || [],
            borderColor: COLORS.positive,
            backgroundColor: 'rgba(125,211,168,0.15)',
            tension: 0.35,
            fill: true
          },

          {
            label: 'Neutral',
            data: data.neutral || [],
            borderColor: COLORS.neutral,
            backgroundColor: 'rgba(253,224,139,0.15)',
            tension: 0.35,
            fill: true
          },

          {
            label: 'Negative',
            data: data.negative || [],
            borderColor: COLORS.negative,
            backgroundColor: 'rgba(248,165,165,0.15)',
            tension: 0.35,
            fill: true
          }

        ]

      },

      options: {

        responsive: true,
        maintainAspectRatio: false,

        interaction: {
          mode: 'index',
          intersect: false
        },

        plugins: {

          legend: {
            position: 'top',
            labels: {
              boxWidth: 12,
              font: {
                family: 'Inter'
              }
            }
          }

        },

        scales: {

          x: {
            grid: {
              display: false
            }
          },

          y: {
            beginAtZero: true,
            grid: {
              color: COLORS.grid
            },
            ticks: {
              precision: 0
            }
          }

        }

      }

    });

  } catch (error) {

    console.error(
      'Error loading sentiment trends:',
      error
    );

  }

}


// =====================================================
// 3. ASPECT-BASED SENTIMENT CHART
// =====================================================

async function initAspectChart() {

  const canvas = document.getElementById(
    'aspectChart'
  );

  if (!canvas) return;

  try {

    const url = buildApiUrl('/api/aspects');

    const data = await fetchChartData(url);

    const ctx = canvas.getContext('2d');

    if (aspectChart) {
      aspectChart.destroy();
    }

    aspectChart = new Chart(ctx, {

      type: 'bar',

      data: {

        labels: data.categories || [],

        datasets: [

          {
            label: 'Positive',
            data: data.positive || [],
            backgroundColor: COLORS.positive,
            borderRadius: 6
          },

          {
            label: 'Neutral',
            data: data.neutral || [],
            backgroundColor: COLORS.neutral,
            borderRadius: 6
          },

          {
            label: 'Negative',
            data: data.negative || [],
            backgroundColor: COLORS.negative,
            borderRadius: 6
          }

        ]

      },

      options: {

        responsive: true,
        maintainAspectRatio: false,

        plugins: {

          legend: {
            position: 'top',
            labels: {
              boxWidth: 12,
              font: {
                family: 'Inter'
              }
            }
          }

        },

        scales: {

          x: {
            grid: {
              display: false
            }
          },

          y: {
            beginAtZero: true,
            grid: {
              color: COLORS.grid
            },
            ticks: {
              precision: 0
            }
          }

        }

      }

    });

  } catch (error) {

    console.error(
      'Error loading aspect analysis:',
      error
    );

  }

}


// =====================================================
// 4. KEYWORD FREQUENCY CHART
// =====================================================

async function initKeywordsChart() {

  const canvas = document.getElementById(
    'keywordsBar'
  );

  if (!canvas) return;

  try {

    const url = buildApiUrl('/api/keywords', {
      top_n: 8
    });

    const data = await fetchChartData(url);

    const unigrams = data.unigrams || [];

    const labels = unigrams.map(
      item => item.word
    );

    const counts = unigrams.map(
      item => item.count
    );

    const ctx = canvas.getContext('2d');

    if (keywordsBarChart) {
      keywordsBarChart.destroy();
    }

    keywordsBarChart = new Chart(ctx, {

      type: 'bar',

      data: {

        labels: labels,

        datasets: [{

          label: 'Occurrences',
          data: counts,
          backgroundColor: COLORS.primary,
          borderRadius: 6

        }]

      },

      options: {

        indexAxis: 'y',
        responsive: true,
        maintainAspectRatio: false,

        plugins: {
          legend: {
            display: false
          }
        },

        scales: {

          x: {
            beginAtZero: true,
            grid: {
              color: COLORS.grid
            },
            ticks: {
              precision: 0
            }
          },

          y: {
            grid: {
              display: false
            }
          }

        }

      }

    });

  } catch (error) {

    console.error(
      'Error loading keyword analysis:',
      error
    );

  }

}
