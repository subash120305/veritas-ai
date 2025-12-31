/**
 * VERITAS AI - Popup Script
 * 
 * Controls the extension popup UI
 */

document.addEventListener('DOMContentLoaded', async () => {
    // ═══════════════════════════════════════════════════════════════
    // ELEMENTS
    // ═══════════════════════════════════════════════════════════════

    const elements = {
        mainToggle: document.getElementById('mainToggle'),
        statusDot: document.getElementById('statusDot'),
        statusText: document.getElementById('statusText'),
        verifiedCount: document.getElementById('verifiedCount'),
        falseCount: document.getElementById('falseCount'),
        uncertainCount: document.getElementById('uncertainCount'),
        totalCount: document.getElementById('totalCount'),
        highlightToggle: document.getElementById('highlightToggle'),
        autoCheckToggle: document.getElementById('autoCheckToggle'),
        panelToggle: document.getElementById('panelToggle'),
    };

    // ═══════════════════════════════════════════════════════════════
    // STATE
    // ═══════════════════════════════════════════════════════════════

    let settings = {
        enabled: true,
        highlightInline: true,
        autoCheck: true,
        showPanel: true,
    };

    // ═══════════════════════════════════════════════════════════════
    // INITIALIZATION
    // ═══════════════════════════════════════════════════════════════

    async function init() {
        // Load settings from storage
        const stored = await chrome.storage.sync.get([
            'enabled',
            'highlightInline',
            'checkAutomatically',
            'showPanel'
        ]);

        settings.enabled = stored.enabled !== false;
        settings.highlightInline = stored.highlightInline !== false;
        settings.autoCheck = stored.checkAutomatically !== false;
        settings.showPanel = stored.showPanel !== false;

        updateUI();

        // Get stats from current tab
        getTabStats();

        // Get global stats
        getGlobalStats();
    }

    function updateUI() {
        // Main toggle
        elements.mainToggle.classList.toggle('active', settings.enabled);
        elements.statusDot.classList.toggle('inactive', !settings.enabled);
        elements.statusText.textContent = settings.enabled
            ? 'Active & Monitoring'
            : 'Paused';

        // Setting toggles
        elements.highlightToggle.classList.toggle('active', settings.highlightInline);
        elements.autoCheckToggle.classList.toggle('active', settings.autoCheck);
        elements.panelToggle.classList.toggle('active', settings.showPanel);
    }

    // ═══════════════════════════════════════════════════════════════
    // STATS
    // ═══════════════════════════════════════════════════════════════

    async function getTabStats() {
        try {
            const [tab] = await chrome.tabs.query({ active: true, currentWindow: true });

            if (!tab) return;

            const response = await chrome.tabs.sendMessage(tab.id, { type: 'GET_STATUS' });

            if (response) {
                animateNumber(elements.verifiedCount, response.verified || 0);
                animateNumber(elements.falseCount, response.false || 0);
                animateNumber(elements.uncertainCount, response.uncertain || 0);
                animateNumber(elements.totalCount, response.claims || 0);
            }
        } catch (error) {
            // Tab might not have content script
            console.log('Could not get tab stats:', error.message);
        }
    }

    async function getGlobalStats() {
        try {
            const response = await chrome.runtime.sendMessage({ type: 'GET_GLOBAL_STATS' });

            if (response) {
                // Could display global stats somewhere
            }
        } catch (error) {
            console.log('Could not get global stats');
        }
    }

    function animateNumber(element, target) {
        const current = parseInt(element.textContent) || 0;
        const duration = 500;
        const startTime = performance.now();

        function update(currentTime) {
            const elapsed = currentTime - startTime;
            const progress = Math.min(elapsed / duration, 1);

            const eased = 1 - Math.pow(1 - progress, 3); // Ease out cubic
            const value = Math.round(current + (target - current) * eased);

            element.textContent = value;

            if (progress < 1) {
                requestAnimationFrame(update);
            }
        }

        requestAnimationFrame(update);
    }

    // ═══════════════════════════════════════════════════════════════
    // EVENT HANDLERS
    // ═══════════════════════════════════════════════════════════════

    elements.mainToggle.addEventListener('click', async () => {
        settings.enabled = !settings.enabled;
        updateUI();

        await chrome.storage.sync.set({ enabled: settings.enabled });

        // Notify content script
        const [tab] = await chrome.tabs.query({ active: true, currentWindow: true });
        if (tab) {
            chrome.tabs.sendMessage(tab.id, {
                type: 'TOGGLE_ENABLED',
                enabled: settings.enabled
            }).catch(() => { });
        }
    });

    elements.highlightToggle.addEventListener('click', async () => {
        settings.highlightInline = !settings.highlightInline;
        elements.highlightToggle.classList.toggle('active', settings.highlightInline);
        await chrome.storage.sync.set({ highlightInline: settings.highlightInline });
    });

    elements.autoCheckToggle.addEventListener('click', async () => {
        settings.autoCheck = !settings.autoCheck;
        elements.autoCheckToggle.classList.toggle('active', settings.autoCheck);
        await chrome.storage.sync.set({ checkAutomatically: settings.autoCheck });
    });

    elements.panelToggle.addEventListener('click', async () => {
        settings.showPanel = !settings.showPanel;
        elements.panelToggle.classList.toggle('active', settings.showPanel);
        await chrome.storage.sync.set({ showPanel: settings.showPanel });
    });

    // Help and Feedback links
    document.getElementById('helpLink').addEventListener('click', (e) => {
        e.preventDefault();
        chrome.tabs.create({ url: 'https://github.com/subash120305/veritas-ai#readme' });
    });

    document.getElementById('feedbackLink').addEventListener('click', (e) => {
        e.preventDefault();
        chrome.tabs.create({ url: 'https://github.com/subash120305/veritas-ai/issues' });
    });

    // ═══════════════════════════════════════════════════════════════
    // START
    // ═══════════════════════════════════════════════════════════════

    init();
});
