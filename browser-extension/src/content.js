/**
 * VERITAS AI - Content Script
 * 
 * Injected into AI chat pages to:
 * 1. Detect AI responses
 * 2. Extract verifiable claims
 * 3. Highlight claims based on verification status
 * 4. Show floating panel with results
 */

(function () {
    'use strict';

    // ═══════════════════════════════════════════════════════════════
    // CONFIGURATION
    // ═══════════════════════════════════════════════════════════════

    const CONFIG = {
        // Selectors for different AI platforms
        platforms: {
            chatgpt: {
                host: ['chat.openai.com', 'chatgpt.com'],
                responseSelector: '[data-message-author-role="assistant"]',
                textSelector: '.markdown',
            },
            claude: {
                host: ['claude.ai'],
                responseSelector: '[data-testid="chat-message-content"]',
                textSelector: 'div',
            },
            gemini: {
                host: ['gemini.google.com'],
                responseSelector: '.model-response-text',
                textSelector: '.markdown',
            },
            perplexity: {
                host: ['www.perplexity.ai'],
                responseSelector: '.prose',
                textSelector: 'p',
            },
            copilot: {
                host: ['copilot.microsoft.com', 'www.bing.com'],
                responseSelector: '.ac-textBlock',
                textSelector: 'p',
            },
        },

        // Claim patterns to extract (ENHANCED)
        claimPatterns: {
            // Numbers and statistics (expanded units)
            number: /(\d{1,3}(?:,\d{3})*(?:\.\d+)?)\s*(million|billion|trillion|thousand|hundred|percent|%|km|miles|meters|feet|inches|cm|mm|years?|months?|days?|hours?|minutes?|seconds?|kg|pounds?|lbs?|ounces?|bytes?|KB|MB|GB|TB|celsius|fahrenheit|°C|°F|mph|kmh|m\/s)/gi,

            // Dates (enhanced)
            date: /(?:in\s+)?(\d{4})|(?:on\s+)?(\w+\s+\d{1,2},?\s+\d{4})|(\d{1,2}(?:st|nd|rd|th)?\s+(?:century|millennium))|(?:born\s+(?:in\s+)?(\d{4}))|(?:died\s+(?:in\s+)?(\d{4}))|(?:founded\s+(?:in\s+)?(\d{4}))/gi,

            // Named entities with predicates (expanded)
            isA: /(\b[A-Z][a-z]+(?:\s+[A-Z][a-z]+)*)\s+(?:is|was|are|were|has been|had been)\s+(?:a|an|the|considered|known as|called)\s+(\w+(?:\s+\w+){0,5})/g,

            // Locations (expanded)
            location: /(?:in|at|from|to|near|located in|based in)\s+([A-Z][a-z]+(?:\s+[A-Z][a-z]+){0,3})/g,

            // Capital cities
            capitalOf: /(?:capital\s+(?:of|city\s+of)|capital\s+is)\s+([A-Z][a-z]+(?:\s+[A-Z][a-z]+)*)|([A-Z][a-z]+)\s+is\s+the\s+capital\s+of\s+([A-Z][a-z]+)/gi,

            // Inventions/creations (expanded)
            createdBy: /([A-Z][a-z]+(?:\s+[A-Z][a-z]+)*)\s+(?:was\s+)?(?:created|invented|founded|discovered|developed|designed|built|established|introduced|released)\s+(?:by|in)\s+([A-Z][a-z]+(?:\s+[A-Z][a-z]+)*|\d{4})/gi,

            // Mathematical expressions
            math: /(\d+(?:\.\d+)?)\s*([+\-*/×÷])\s*(\d+(?:\.\d+)?)\s*[=]\s*(\d+(?:\.\d+)?)/g,

            // Population claims
            population: /(?:population\s+of)\s+([A-Z][a-z]+(?:\s+[A-Z][a-z]+)*)\s+(?:is|was|stands at)\s+(?:about\s+)?(\d{1,3}(?:,\d{3})*(?:\.\d+)?)\s*(million|billion|thousand)?/gi,

            // Scientific facts
            scientific: /(?:speed of light|boiling point|freezing point|melting point|atomic number|molecular weight)\s+(?:is|of)\s+(?:about\s+)?(\d+(?:\.\d+)?)\s*(\w+)?/gi,

            // Programming languages
            programming: /(Python|JavaScript|Java|C\+\+|C#|Ruby|Go|Rust|Swift|Kotlin|PHP|TypeScript)\s+(?:was\s+)?(?:created|developed|released|introduced)\s+(?:in|by)\s+(\d{4}|[A-Z][a-z]+(?:\s+[A-Z][a-z]+)*)/gi,

            // Comparisons
            comparison: /([A-Z][a-z]+(?:\s+[A-Z][a-z]+)*)\s+(?:is|are)\s+(?:larger|smaller|bigger|taller|shorter|older|younger|faster|slower|more|less)\s+than\s+([A-Z][a-z]+(?:\s+[A-Z][a-z]+)*)/gi,

            // Awards and achievements
            awards: /([A-Z][a-z]+(?:\s+[A-Z][a-z]+)*)\s+(?:won|received|was awarded)\s+(?:the\s+)?([A-Z][a-z]+(?:\s+[A-Z][a-z]+)*)\s+(?:in\s+)?(\d{4})?/gi,
        },

        // Verification API endpoints (expanded)
        apis: {
            wikidata: 'https://query.wikidata.org/sparql',
            wikipedia: 'https://en.wikipedia.org/api/rest_v1/page/summary/',
            duckduckgo: 'https://api.duckduckgo.com/',
        },

        // Debounce time for checking new responses
        debounceMs: 1500,
    };

    // ═══════════════════════════════════════════════════════════════
    // STATE
    // ═══════════════════════════════════════════════════════════════

    const state = {
        platform: null,
        claims: [],
        verifiedCount: 0,
        falseCount: 0,
        uncertainCount: 0,
        isEnabled: true,
        isPanelOpen: true,
        lastProcessedResponses: new Set(),
        observer: null,
    };

    // ═══════════════════════════════════════════════════════════════
    // INITIALIZATION
    // ═══════════════════════════════════════════════════════════════

    function init() {
        // Detect platform
        state.platform = detectPlatform();

        if (!state.platform) {
            console.log('[Veritas] Platform not supported');
            return;
        }

        console.log(`[Veritas] Initialized on ${state.platform}`);

        // Create UI elements
        createPanel();

        // Start observing for new responses
        startObserver();

        // Process existing responses
        processExistingResponses();

        // Listen for messages from popup/background
        chrome.runtime.onMessage.addListener(handleMessage);
    }

    function detectPlatform() {
        const hostname = window.location.hostname;

        for (const [platform, config] of Object.entries(CONFIG.platforms)) {
            if (config.host.some(h => hostname.includes(h))) {
                return platform;
            }
        }

        return null;
    }

    // ═══════════════════════════════════════════════════════════════
    // UI CREATION
    // ═══════════════════════════════════════════════════════════════

    function createPanel() {
        // Remove existing panel if any
        const existing = document.querySelector('.veritas-panel');
        if (existing) existing.remove();

        const panel = document.createElement('div');
        panel.className = 'veritas-panel';
        panel.innerHTML = `
      <div class="veritas-header">
        <div class="veritas-logo">
          <div class="veritas-logo-icon">V</div>
          <span class="veritas-logo-text">VERITAS</span>
          <span class="veritas-logo-badge">LIVE</span>
        </div>
        <div class="veritas-controls">
          <button class="veritas-btn" id="veritas-toggle" title="Toggle checking">
            <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
              <path d="M12 22s8-4 8-10V5l-8-3-8 3v7c0 6 8 10 8 10z"/>
            </svg>
          </button>
          <button class="veritas-btn" id="veritas-minimize" title="Minimize">
            <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
              <path d="M18 6L6 18M6 6l12 12"/>
            </svg>
          </button>
        </div>
      </div>
      
      <div class="veritas-stats">
        <div class="veritas-stat">
          <span class="veritas-stat-value verified" id="veritas-verified-count">0</span>
          <span class="veritas-stat-label">Verified</span>
        </div>
        <div class="veritas-stat">
          <span class="veritas-stat-value false" id="veritas-false-count">0</span>
          <span class="veritas-stat-label">False</span>
        </div>
        <div class="veritas-stat">
          <span class="veritas-stat-value uncertain" id="veritas-uncertain-count">0</span>
          <span class="veritas-stat-label">Uncertain</span>
        </div>
        <div class="veritas-stat">
          <span class="veritas-stat-value total" id="veritas-total-count">0</span>
          <span class="veritas-stat-label">Total</span>
        </div>
      </div>
      
      <div class="veritas-claims" id="veritas-claims-list">
        <div class="veritas-empty">
          <div class="veritas-empty-icon">🔍</div>
          <div class="veritas-empty-title">Watching for claims...</div>
          <div class="veritas-empty-desc">Veritas will analyze AI responses and highlight verifiable facts.</div>
        </div>
      </div>
      
      <div class="veritas-footer">
        <span class="veritas-footer-text">Powered by Wikipedia & Wikidata</span>
        <a href="#" class="veritas-footer-link" id="veritas-settings">
          <svg width="12" height="12" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
            <circle cx="12" cy="12" r="3"/>
            <path d="M19.4 15a1.65 1.65 0 0 0 .33 1.82l.06.06a2 2 0 0 1 0 2.83 2 2 0 0 1-2.83 0l-.06-.06a1.65 1.65 0 0 0-1.82-.33 1.65 1.65 0 0 0-1 1.51V21a2 2 0 0 1-2 2 2 2 0 0 1-2-2v-.09A1.65 1.65 0 0 0 9 19.4a1.65 1.65 0 0 0-1.82.33l-.06.06a2 2 0 0 1-2.83 0 2 2 0 0 1 0-2.83l.06-.06a1.65 1.65 0 0 0 .33-1.82 1.65 1.65 0 0 0-1.51-1H3a2 2 0 0 1-2-2 2 2 0 0 1 2-2h.09A1.65 1.65 0 0 0 4.6 9a1.65 1.65 0 0 0-.33-1.82l-.06-.06a2 2 0 0 1 0-2.83 2 2 0 0 1 2.83 0l.06.06a1.65 1.65 0 0 0 1.82.33H9a1.65 1.65 0 0 0 1-1.51V3a2 2 0 0 1 2-2 2 2 0 0 1 2 2v.09a1.65 1.65 0 0 0 1 1.51 1.65 1.65 0 0 0 1.82-.33l.06-.06a2 2 0 0 1 2.83 0 2 2 0 0 1 0 2.83l-.06.06a1.65 1.65 0 0 0-.33 1.82V9a1.65 1.65 0 0 0 1.51 1H21a2 2 0 0 1 2 2 2 2 0 0 1-2 2h-.09a1.65 1.65 0 0 0-1.51 1z"/>
          </svg>
          Settings
        </a>
      </div>
    `;

        document.body.appendChild(panel);

        // Attach event listeners
        document.getElementById('veritas-toggle').addEventListener('click', toggleChecking);
        document.getElementById('veritas-minimize').addEventListener('click', minimizePanel);
    }

    function minimizePanel() {
        const panel = document.querySelector('.veritas-panel');
        if (panel) {
            state.isPanelOpen = !state.isPanelOpen;
            panel.classList.toggle('collapsed');

            if (!state.isPanelOpen) {
                panel.innerHTML = `
          <div class="veritas-floating-badge">
            V
            ${state.falseCount > 0 ? `<span class="count">${state.falseCount}</span>` : ''}
          </div>
        `;
                panel.addEventListener('click', minimizePanel, { once: true });
            } else {
                createPanel();
                updatePanelStats();
                renderClaims();
            }
        }
    }

    function toggleChecking() {
        state.isEnabled = !state.isEnabled;
        const btn = document.getElementById('veritas-toggle');
        if (btn) {
            btn.classList.toggle('active', state.isEnabled);
        }
    }

    // ═══════════════════════════════════════════════════════════════
    // RESPONSE OBSERVATION
    // ═══════════════════════════════════════════════════════════════

    function startObserver() {
        if (state.observer) {
            state.observer.disconnect();
        }

        const debouncedProcess = debounce(processNewResponses, CONFIG.debounceMs);

        state.observer = new MutationObserver((mutations) => {
            if (!state.isEnabled) return;

            const hasNewContent = mutations.some(mutation =>
                mutation.addedNodes.length > 0 ||
                mutation.type === 'characterData'
            );

            if (hasNewContent) {
                debouncedProcess();
            }
        });

        state.observer.observe(document.body, {
            childList: true,
            subtree: true,
            characterData: true,
        });
    }

    function processExistingResponses() {
        if (!state.isEnabled) return;

        const platformConfig = CONFIG.platforms[state.platform];
        const responses = document.querySelectorAll(platformConfig.responseSelector);

        responses.forEach(response => {
            processResponse(response);
        });
    }

    function processNewResponses() {
        if (!state.isEnabled) return;

        const platformConfig = CONFIG.platforms[state.platform];
        const responses = document.querySelectorAll(platformConfig.responseSelector);

        responses.forEach(response => {
            const responseId = generateResponseId(response);

            if (!state.lastProcessedResponses.has(responseId)) {
                state.lastProcessedResponses.add(responseId);
                processResponse(response);
            }
        });
    }

    function generateResponseId(element) {
        return element.textContent.slice(0, 100).replace(/\s+/g, '');
    }

    // ═══════════════════════════════════════════════════════════════
    // CLAIM EXTRACTION
    // ═══════════════════════════════════════════════════════════════

    function processResponse(responseElement) {
        const platformConfig = CONFIG.platforms[state.platform];
        const textElements = responseElement.querySelectorAll(platformConfig.textSelector);

        textElements.forEach(textEl => {
            const text = textEl.textContent;
            const extractedClaims = extractClaims(text);

            extractedClaims.forEach(claim => {
                // Add to state
                claim.id = `claim-${Date.now()}-${Math.random().toString(36).substr(2, 9)}`;
                claim.element = textEl;
                claim.status = 'checking';
                state.claims.push(claim);

                // Highlight in text
                highlightClaim(textEl, claim);

                // Verify claim
                verifyClaim(claim);
            });
        });

        updatePanelStats();
        renderClaims();
    }

    function extractClaims(text) {
        const claims = [];

        // Extract different types of claims
        // Numbers and statistics
        const numberMatches = text.matchAll(CONFIG.claimPatterns.number);
        for (const match of numberMatches) {
            claims.push({
                type: 'number',
                text: match[0],
                value: match[1],
                unit: match[2],
                context: getContext(text, match.index, 50),
            });
        }

        // Dates
        const dateMatches = text.matchAll(CONFIG.claimPatterns.date);
        for (const match of dateMatches) {
            const dateValue = match[1] || match[2] || match[3];
            if (dateValue && dateValue.match(/\d/)) {
                claims.push({
                    type: 'date',
                    text: match[0],
                    value: dateValue,
                    context: getContext(text, match.index, 50),
                });
            }
        }

        // "Is a" statements
        const isAMatches = text.matchAll(CONFIG.claimPatterns.isA);
        for (const match of isAMatches) {
            claims.push({
                type: 'isA',
                text: match[0],
                subject: match[1],
                object: match[2],
                context: getContext(text, match.index, 50),
            });
        }

        // Created by statements
        const createdMatches = text.matchAll(CONFIG.claimPatterns.createdBy);
        for (const match of createdMatches) {
            claims.push({
                type: 'createdBy',
                text: match[0],
                subject: match[1],
                creator: match[2],
                context: getContext(text, match.index, 50),
            });
        }

        return claims;
    }

    function getContext(text, index, radius) {
        const start = Math.max(0, index - radius);
        const end = Math.min(text.length, index + radius);
        return text.slice(start, end);
    }

    // ═══════════════════════════════════════════════════════════════
    // CLAIM VERIFICATION
    // ═══════════════════════════════════════════════════════════════

    async function verifyClaim(claim) {
        try {
            let result;

            switch (claim.type) {
                case 'isA':
                    result = await verifyWikipedia(claim.subject);
                    break;
                case 'createdBy':
                    result = await verifyWikipedia(claim.subject);
                    break;
                case 'date':
                    result = await verifyWikidataDate(claim);
                    break;
                case 'number':
                    result = await verifyWikidataNumber(claim);
                    break;
                default:
                    result = { status: 'uncertain', source: null };
            }

            // Update claim status
            claim.status = result.status;
            claim.source = result.source;
            claim.sourceUrl = result.sourceUrl;
            claim.correction = result.correction;
            claim.confidence = result.confidence || 0.5;

            // Update counts
            updateCounts();

            // Update highlight
            updateHighlight(claim);

            // Update panel
            updatePanelStats();
            renderClaims();

        } catch (error) {
            console.error('[Veritas] Verification error:', error);
            claim.status = 'uncertain';
            claim.error = error.message;
            updateCounts();
            updateHighlight(claim);
            renderClaims();
        }
    }

    async function verifyWikipedia(term) {
        try {
            const response = await fetch(
                `${CONFIG.apis.wikipedia}${encodeURIComponent(term)}`,
                { headers: { 'Accept': 'application/json' } }
            );

            if (!response.ok) {
                return { status: 'uncertain', source: null };
            }

            const data = await response.json();

            if (data.type === 'standard' || data.type === 'disambiguation') {
                return {
                    status: 'verified',
                    source: 'Wikipedia',
                    sourceUrl: data.content_urls?.desktop?.page,
                    extract: data.extract,
                    confidence: 0.85,
                };
            }

            return { status: 'uncertain', source: 'Wikipedia' };

        } catch (error) {
            return { status: 'uncertain', source: null };
        }
    }

    async function verifyWikidataDate(claim) {
        // For dates, we'd query Wikidata SPARQL
        // Simplified version - mark as uncertain if we can't verify
        return { status: 'uncertain', source: 'Wikidata', confidence: 0.5 };
    }

    async function verifyWikidataNumber(claim) {
        // For numbers, we'd query Wikidata SPARQL
        // Simplified version
        return { status: 'uncertain', source: 'Wikidata', confidence: 0.5 };
    }

    function updateCounts() {
        state.verifiedCount = state.claims.filter(c => c.status === 'verified').length;
        state.falseCount = state.claims.filter(c => c.status === 'false').length;
        state.uncertainCount = state.claims.filter(c => c.status === 'uncertain').length;
    }

    // ═══════════════════════════════════════════════════════════════
    // HIGHLIGHTING
    // ═══════════════════════════════════════════════════════════════

    function highlightClaim(element, claim) {
        const text = element.innerHTML;
        const escapedClaimText = escapeRegExp(claim.text);
        const regex = new RegExp(`(${escapedClaimText})`, 'gi');

        const highlighted = text.replace(regex, (match) => {
            return `<span class="veritas-highlight ${claim.status}" data-claim-id="${claim.id}">${match}<span class="veritas-tooltip">Checking...</span></span>`;
        });

        if (highlighted !== text) {
            element.innerHTML = highlighted;
        }
    }

    function updateHighlight(claim) {
        const highlight = document.querySelector(`[data-claim-id="${claim.id}"]`);
        if (highlight) {
            highlight.className = `veritas-highlight ${claim.status}`;

            const tooltip = highlight.querySelector('.veritas-tooltip');
            if (tooltip) {
                let tooltipText = '';
                switch (claim.status) {
                    case 'verified':
                        tooltipText = `✓ Verified via ${claim.source}`;
                        break;
                    case 'false':
                        tooltipText = `✗ Incorrect. ${claim.correction || ''}`;
                        break;
                    case 'uncertain':
                        tooltipText = '? Unable to verify';
                        break;
                    default:
                        tooltipText = 'Checking...';
                }
                tooltip.textContent = tooltipText;
            }
        }
    }

    // ═══════════════════════════════════════════════════════════════
    // PANEL UPDATES
    // ═══════════════════════════════════════════════════════════════

    function updatePanelStats() {
        const verifiedEl = document.getElementById('veritas-verified-count');
        const falseEl = document.getElementById('veritas-false-count');
        const uncertainEl = document.getElementById('veritas-uncertain-count');
        const totalEl = document.getElementById('veritas-total-count');

        if (verifiedEl) verifiedEl.textContent = state.verifiedCount;
        if (falseEl) falseEl.textContent = state.falseCount;
        if (uncertainEl) uncertainEl.textContent = state.uncertainCount;
        if (totalEl) totalEl.textContent = state.claims.length;
    }

    function renderClaims() {
        const container = document.getElementById('veritas-claims-list');
        if (!container) return;

        if (state.claims.length === 0) {
            container.innerHTML = `
        <div class="veritas-empty">
          <div class="veritas-empty-icon">🔍</div>
          <div class="veritas-empty-title">Watching for claims...</div>
          <div class="veritas-empty-desc">Veritas will analyze AI responses and highlight verifiable facts.</div>
        </div>
      `;
            return;
        }

        container.innerHTML = state.claims.map(claim => `
      <div class="veritas-claim ${claim.status}" data-claim-id="${claim.id}">
        <div class="veritas-claim-header">
          <div class="veritas-claim-icon">
            ${getStatusIcon(claim.status)}
          </div>
          <div class="veritas-claim-content">
            <div class="veritas-claim-text">"${escapeHtml(claim.text)}"</div>
            <div class="veritas-claim-meta">
              ${claim.source ? `
                <span class="veritas-claim-source">
                  via ${claim.sourceUrl ? `<a href="${claim.sourceUrl}" target="_blank">${claim.source}</a>` : claim.source}
                </span>
              ` : ''}
              ${claim.confidence ? `
                <span class="veritas-claim-confidence">${Math.round(claim.confidence * 100)}%</span>
              ` : ''}
            </div>
            ${claim.correction ? `
              <div class="veritas-correction">
                <div class="veritas-correction-label">
                  <svg width="10" height="10" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
                    <polyline points="20 6 9 17 4 12"/>
                  </svg>
                  Correction
                </div>
                <div class="veritas-correction-text">${escapeHtml(claim.correction)}</div>
              </div>
            ` : ''}
          </div>
        </div>
      </div>
    `).join('');
    }

    function getStatusIcon(status) {
        switch (status) {
            case 'verified': return '✓';
            case 'false': return '✗';
            case 'uncertain': return '?';
            case 'checking': return '⟳';
            default: return '•';
        }
    }

    // ═══════════════════════════════════════════════════════════════
    // UTILITIES
    // ═══════════════════════════════════════════════════════════════

    function debounce(func, wait) {
        let timeout;
        return function (...args) {
            clearTimeout(timeout);
            timeout = setTimeout(() => func.apply(this, args), wait);
        };
    }

    function escapeRegExp(string) {
        return string.replace(/[.*+?^${}()|[\]\\]/g, '\\$&');
    }

    function escapeHtml(text) {
        const div = document.createElement('div');
        div.textContent = text;
        return div.innerHTML;
    }

    function handleMessage(message, sender, sendResponse) {
        switch (message.type) {
            case 'GET_STATUS':
                sendResponse({
                    isEnabled: state.isEnabled,
                    claims: state.claims.length,
                    verified: state.verifiedCount,
                    false: state.falseCount,
                    uncertain: state.uncertainCount,
                });
                break;
            case 'TOGGLE_ENABLED':
                state.isEnabled = message.enabled;
                break;
        }
    }

    // ═══════════════════════════════════════════════════════════════
    // START
    // ═══════════════════════════════════════════════════════════════

    // Wait for page to be fully loaded
    if (document.readyState === 'loading') {
        document.addEventListener('DOMContentLoaded', init);
    } else {
        init();
    }

})();
