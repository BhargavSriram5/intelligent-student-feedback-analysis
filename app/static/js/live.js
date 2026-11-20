
/**
 * Real-Time Student Feedback Dashboard
 *
 * Features:
 * 1. Server-Sent Events (SSE)
 * 2. REAL / SYNTHETIC / ALL filtering
 * 3. Automatic polling fallback
 * 4. New feedback notifications
 * 5. Automatic dashboard synchronization
 * 6. No mixing of synthetic and real data
 */

class LiveDashboardManager {

  constructor() {
    this.eventSource = null;
    this.pollingTimer = null;
    this.isLive = false;
    this.refreshScheduled = false;

    this.statusBadge = document.getElementById(
      'live-status-badge'
    );

    this.recentListEl = document.getElementById(
      'recent-feedback-container'
    );

    this.lastFeedbackId = null;

    this.dataSource = this.getSelectedDataSource();

    this.lastTotal = this.readCurrentTotal();

    this.init();
  }


  // =========================================
  // DETECT CURRENT DATA SOURCE
  // =========================================

  getSelectedDataSource() {

    const params = new URLSearchParams(
      window.location.search
    );

    let source = (
      params.get('data_source') || 'REAL'
    ).toUpperCase();

    if (!['REAL', 'SYNTHETIC', 'ALL'].includes(source)) {
      source = 'REAL';
    }

    return source;
  }


  // =========================================
  // READ CURRENT FEEDBACK COUNT
  // =========================================

  readCurrentTotal() {

    const element = document.getElementById(
      'kpi-total-feedback'
    );

    if (!element) return 0;

    const value = element.textContent
      .replace(/,/g, '')
      .trim();

    return Number(value) || 0;
  }


  // =========================================
  // INITIALIZE LIVE CONNECTION
  // =========================================

  init() {

    if (typeof window.EventSource !== 'undefined') {
      this.connectSSE();
    } else {
      console.warn(
        'SSE is unavailable. Using polling fallback.'
      );

      this.startPolling();
    }
  }


  // =========================================
  // CONNECT TO SERVER-SENT EVENTS
  // =========================================

  connectSSE() {

    try {

      this.eventSource = new EventSource(
        '/api/stream'
      );

      this.eventSource.addEventListener(
        'connected',
        () => {

          this.stopPolling();

          this.setLiveState(
            true,
            'Live SSE'
          );

          // Catch submissions missed during reconnect
          this.fetchLatestStats();
        }
      );

      this.eventSource.addEventListener(
        'new_feedback',
        (event) => {

          try {

            const feedback = JSON.parse(
              event.data
            );

            this.handleIncomingFeedback(
              feedback
            );

          } catch (error) {

            console.error(
              'Unable to process feedback event:',
              error
            );

          }
        }
      );

      this.eventSource.onerror = () => {

        console.warn(
          'SSE interrupted. Using polling fallback.'
        );

        this.setLiveState(
          false,
          'Reconnecting...'
        );

        if (this.eventSource) {
          this.eventSource.close();
          this.eventSource = null;
        }

        this.startPolling();
      };

    } catch (error) {

      console.error(
        'SSE connection failed:',
        error
      );

      this.startPolling();
    }
  }


  // =========================================
  // POLLING FALLBACK
  // =========================================

  startPolling() {

    if (this.pollingTimer) return;

    this.setLiveState(
      true,
      'Polling (5s)'
    );

    this.fetchLatestStats();

    this.pollingTimer = setInterval(() => {
      this.fetchLatestStats();
    }, 5000);
  }


  stopPolling() {

    if (this.pollingTimer) {

      clearInterval(this.pollingTimer);

      this.pollingTimer = null;
    }
  }


  // =========================================
  // LIVE STATUS INDICATOR
  // =========================================

  setLiveState(isOnline, message) {

    this.isLive = isOnline;

    if (!this.statusBadge) return;

    const textElement =
      this.statusBadge.querySelector('.live-text')
      || this.statusBadge;

    textElement.textContent = message ||
      (isOnline ? 'Live' : 'Offline');

    const dot = this.statusBadge.querySelector(
      '.pulse-dot'
    );

    if (dot) {

      dot.style.background = isOnline
        ? 'var(--positive)'
        : 'var(--negative)';
    }
  }


  // =========================================
  // CHECK IF INCOMING FEEDBACK IS RELEVANT
  // =========================================

  shouldProcessFeedback(feedback) {

    if (!feedback) return false;

    // ALL mode accepts every new submission
    if (this.dataSource === 'ALL') {
      return true;
    }

    // Old events without source are not assumed
    // to belong to REAL or SYNTHETIC.
    const incomingSource = String(
      feedback.data_source || ''
    ).toUpperCase();

    return incomingSource === this.dataSource;
  }


  // =========================================
  // HANDLE NEW FEEDBACK
  // =========================================

  handleIncomingFeedback(feedback) {

    if (!feedback || !feedback.id) return;

    if (feedback.id === this.lastFeedbackId) {
      return;
    }

    this.lastFeedbackId = feedback.id;

    if (!this.shouldProcessFeedback(feedback)) {
      return;
    }

    const sentiment = (
      feedback.sentiment_label || 'Neutral'
    );

    const course = (
      feedback.course_code || 'Course'
    );

    // Display notification if helper exists
    if (typeof showToast === 'function') {

      showToast(
        `New ${sentiment} feedback received for ${course}!`,
        'success'
      );

    }

    // Keep all server-rendered statistics,
    // charts, concerns, and recent items consistent.
    this.scheduleDashboardRefresh();
  }


  // =========================================
  // SYNCHRONIZE ENTIRE DASHBOARD
  // =========================================

  scheduleDashboardRefresh() {

    if (this.refreshScheduled) return;

    this.refreshScheduled = true;

    // Debounce multiple simultaneous events.
    // Reloading also refreshes NLP charts
    // and the five most recent feedback entries.
    setTimeout(() => {

      window.location.reload();

    }, 800);
  }


  // =========================================
  // FETCH LATEST FILTERED STATISTICS
  // =========================================

  async fetchLatestStats() {

    try {

      const params = new URLSearchParams({
        data_source: this.dataSource
      });

      const response = await fetch(
        `/api/stats?${params.toString()}`,
        {
          cache: 'no-store'
        }
      );

      if (!response.ok) {

        throw new Error(
          `Statistics request failed: ${response.status}`
        );

      }

      const stats = await response.json();

      const latestTotal = Number(
        stats.total || 0
      );

      // Only refresh if the selected dataset changed
      if (latestTotal !== this.lastTotal) {

        this.scheduleDashboardRefresh();

      }

    } catch (error) {

      console.error(
        'Unable to synchronize statistics:',
        error
      );

    }
  }


  // =========================================
  // CLEAN UP CONNECTIONS
  // =========================================

  destroy() {

    if (this.eventSource) {

      this.eventSource.close();

      this.eventSource = null;
    }

    this.stopPolling();
  }

}


// =========================================
// INITIALIZE WHEN DASHBOARD LOADS
// =========================================

document.addEventListener(
  'DOMContentLoaded',
  () => {

    if (
      !document.getElementById(
        'kpi-total-feedback'
      )
    ) {
      return;
    }

    window.liveManager =
      new LiveDashboardManager();

  }
);


// =========================================
// CLEAN UP WHEN LEAVING PAGE
// =========================================

window.addEventListener(
  'pagehide',
  () => {

    if (window.liveManager) {

      window.liveManager.destroy();

    }
  }
);
