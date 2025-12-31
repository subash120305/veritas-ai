/**
 * VERITAS AI - Background Service Worker
 * 
 * Handles:
 * 1. Cross-origin API requests (Wikipedia, Wikidata)
 * 2. Storage management
 * 3. Extension state
 */

// ═══════════════════════════════════════════════════════════════
// STATE
// ═══════════════════════════════════════════════════════════════

let globalStats = {
    totalChecked: 0,
    totalVerified: 0,
    totalFalse: 0,
    sessionsAnalyzed: 0,
};

// ═══════════════════════════════════════════════════════════════
// MESSAGE HANDLING
// ═══════════════════════════════════════════════════════════════

chrome.runtime.onMessage.addListener((message, sender, sendResponse) => {
    switch (message.type) {
        case 'VERIFY_WIKIPEDIA':
            verifyWikipedia(message.term)
                .then(sendResponse)
                .catch(err => sendResponse({ error: err.message }));
            return true; // Async response

        case 'VERIFY_WIKIDATA':
            verifyWikidata(message.query)
                .then(sendResponse)
                .catch(err => sendResponse({ error: err.message }));
            return true;

        case 'VERIFY_DUCKDUCKGO':
            verifyDuckDuckGo(message.query)
                .then(sendResponse)
                .catch(err => sendResponse({ error: err.message }));
            return true;

        case 'VERIFY_MATH':
            verifyMath(message.expression)
                .then(sendResponse)
                .catch(err => sendResponse({ error: err.message }));
            return true;

        case 'VERIFY_ENTITY':
            verifyEntity(message.entity, message.claim)
                .then(sendResponse)
                .catch(err => sendResponse({ error: err.message }));
            return true;

        case 'GET_GLOBAL_STATS':
            sendResponse(globalStats);
            break;

        case 'UPDATE_STATS':
            updateStats(message.data);
            break;

        default:
            break;
    }
});

// ═══════════════════════════════════════════════════════════════
// WIKIPEDIA API
// ═══════════════════════════════════════════════════════════════

async function verifyWikipedia(term) {
    try {
        const url = `https://en.wikipedia.org/api/rest_v1/page/summary/${encodeURIComponent(term)}`;

        const response = await fetch(url, {
            headers: {
                'Accept': 'application/json',
                'User-Agent': 'VeritasAI/1.0 (Browser Extension for Fact-Checking)'
            }
        });

        if (!response.ok) {
            if (response.status === 404) {
                return { found: false, source: 'Wikipedia' };
            }
            throw new Error(`Wikipedia API error: ${response.status}`);
        }

        const data = await response.json();

        return {
            found: true,
            source: 'Wikipedia',
            title: data.title,
            extract: data.extract,
            url: data.content_urls?.desktop?.page,
            thumbnail: data.thumbnail?.source,
            pageType: data.type,
        };

    } catch (error) {
        console.error('[Veritas BG] Wikipedia error:', error);
        return { found: false, error: error.message };
    }
}

// ═══════════════════════════════════════════════════════════════
// WIKIDATA SPARQL API
// ═══════════════════════════════════════════════════════════════

async function verifyWikidata(sparqlQuery) {
    try {
        const url = 'https://query.wikidata.org/sparql';

        const response = await fetch(url, {
            method: 'POST',
            headers: {
                'Accept': 'application/json',
                'Content-Type': 'application/x-www-form-urlencoded',
                'User-Agent': 'VeritasAI/1.0 (Browser Extension for Fact-Checking)'
            },
            body: `query=${encodeURIComponent(sparqlQuery)}`
        });

        if (!response.ok) {
            throw new Error(`Wikidata API error: ${response.status}`);
        }

        const data = await response.json();

        return {
            found: data.results.bindings.length > 0,
            source: 'Wikidata',
            results: data.results.bindings,
        };

    } catch (error) {
        console.error('[Veritas BG] Wikidata error:', error);
        return { found: false, error: error.message };
    }
}

// ═══════════════════════════════════════════════════════════════
// SPARQL QUERY BUILDERS
// ═══════════════════════════════════════════════════════════════

function buildPopulationQuery(city) {
    return `
    SELECT ?population WHERE {
      ?city rdfs:label "${city}"@en .
      ?city wdt:P1082 ?population .
    }
    LIMIT 1
  `;
}

function buildCapitalQuery(country) {
    return `
    SELECT ?capitalLabel WHERE {
      ?country rdfs:label "${country}"@en .
      ?country wdt:P36 ?capital .
      ?capital rdfs:label ?capitalLabel .
      FILTER(LANG(?capitalLabel) = "en")
    }
    LIMIT 1
  `;
}

function buildBirthYearQuery(person) {
    return `
    SELECT ?birthYear WHERE {
      ?person rdfs:label "${person}"@en .
      ?person wdt:P569 ?birthDate .
      BIND(YEAR(?birthDate) AS ?birthYear)
    }
    LIMIT 1
  `;
}

function buildFoundedQuery(entity) {
    return `
    SELECT ?foundedYear ?founderLabel WHERE {
      ?entity rdfs:label "${entity}"@en .
      OPTIONAL { ?entity wdt:P571 ?founded . BIND(YEAR(?founded) AS ?foundedYear) }
      OPTIONAL { 
        ?entity wdt:P112 ?founder .
        ?founder rdfs:label ?founderLabel .
        FILTER(LANG(?founderLabel) = "en")
      }
    }
    LIMIT 1
  `;
}

// ═══════════════════════════════════════════════════════════════
// DUCKDUCKGO INSTANT ANSWER API
// ═══════════════════════════════════════════════════════════════

async function verifyDuckDuckGo(query) {
    try {
        const url = `https://api.duckduckgo.com/?q=${encodeURIComponent(query)}&format=json&no_html=1`;

        const response = await fetch(url, {
            headers: {
                'Accept': 'application/json'
            }
        });

        if (!response.ok) {
            throw new Error(`DuckDuckGo API error: ${response.status}`);
        }

        const data = await response.json();

        if (data.AbstractText || data.Answer) {
            return {
                found: true,
                source: 'DuckDuckGo',
                answer: data.Answer || null,
                abstract: data.AbstractText || null,
                url: data.AbstractURL || null,
                image: data.Image || null,
            };
        }

        return { found: false, source: 'DuckDuckGo' };

    } catch (error) {
        console.error('[Veritas BG] DuckDuckGo error:', error);
        return { found: false, error: error.message };
    }
}

// ═══════════════════════════════════════════════════════════════
// MATH VERIFICATION (Simple calculations)
// ═══════════════════════════════════════════════════════════════

async function verifyMath(expression) {
    try {
        // Clean the expression
        const cleaned = expression
            .replace(/[^0-9+\-*/().^%\s]/g, '')
            .replace(/\^/g, '**');

        // Safe evaluation using Function constructor
        const result = Function('"use strict"; return (' + cleaned + ')')();

        if (isNaN(result) || !isFinite(result)) {
            return { found: false, source: 'Math', error: 'Invalid result' };
        }

        return {
            found: true,
            source: 'Math',
            expression: expression,
            result: result,
            confidence: 1.0,
        };

    } catch (error) {
        console.error('[Veritas BG] Math error:', error);
        return { found: false, source: 'Math', error: error.message };
    }
}

// ═══════════════════════════════════════════════════════════════
// COMPREHENSIVE ENTITY VERIFICATION
// ═══════════════════════════════════════════════════════════════

async function verifyEntity(entity, claim) {
    try {
        // First try Wikipedia
        const wikiResult = await verifyWikipedia(entity);

        if (wikiResult.found && wikiResult.extract) {
            // Check if the claim is mentioned in the Wikipedia extract
            const claimLower = claim.toLowerCase();
            const extractLower = wikiResult.extract.toLowerCase();

            // Extract key terms from claim
            const claimTerms = claimLower.split(/\s+/).filter(t => t.length > 3);
            const matchingTerms = claimTerms.filter(term => extractLower.includes(term));
            const matchRatio = matchingTerms.length / claimTerms.length;

            return {
                found: true,
                source: 'Wikipedia',
                verified: matchRatio > 0.5,
                confidence: matchRatio,
                extract: wikiResult.extract,
                url: wikiResult.url,
                matchingTerms: matchingTerms,
            };
        }

        // Fallback to DuckDuckGo
        const ddgResult = await verifyDuckDuckGo(entity);

        if (ddgResult.found) {
            return {
                found: true,
                source: 'DuckDuckGo',
                verified: false, // Can't verify, just found info
                confidence: 0.5,
                abstract: ddgResult.abstract,
                url: ddgResult.url,
            };
        }

        return { found: false, source: 'Multiple' };

    } catch (error) {
        console.error('[Veritas BG] Entity verification error:', error);
        return { found: false, error: error.message };
    }
}

// ═══════════════════════════════════════════════════════════════
// ADVANCED WIKIDATA QUERIES
// ═══════════════════════════════════════════════════════════════

async function verifyPopulation(city) {
    const query = buildPopulationQuery(city);
    return await verifyWikidata(query);
}

async function verifyCapital(country) {
    const query = buildCapitalQuery(country);
    return await verifyWikidata(query);
}

async function verifyBirthYear(person) {
    const query = buildBirthYearQuery(person);
    return await verifyWikidata(query);
}

async function verifyFounded(entity) {
    const query = buildFoundedQuery(entity);
    return await verifyWikidata(query);
}

// ═══════════════════════════════════════════════════════════════
// STATS MANAGEMENT
// ═══════════════════════════════════════════════════════════════

function updateStats(data) {
    if (data.verified) globalStats.totalVerified += data.verified;
    if (data.false) globalStats.totalFalse += data.false;
    if (data.checked) globalStats.totalChecked += data.checked;
    if (data.session) globalStats.sessionsAnalyzed += 1;

    // Persist to storage
    chrome.storage.local.set({ globalStats });
}

// Load stats on startup
chrome.storage.local.get('globalStats', (result) => {
    if (result.globalStats) {
        globalStats = result.globalStats;
    }
});

// ═══════════════════════════════════════════════════════════════
// INSTALLATION
// ═══════════════════════════════════════════════════════════════

chrome.runtime.onInstalled.addListener((details) => {
    if (details.reason === 'install') {
        console.log('[Veritas] Extension installed');

        // Set default settings
        chrome.storage.sync.set({
            enabled: true,
            showPanel: true,
            highlightInline: true,
            checkAutomatically: true,
            confidenceThreshold: 0.7,
        });

        // Open welcome page (optional)
        // chrome.tabs.create({ url: 'welcome.html' });
    }
});

// ═══════════════════════════════════════════════════════════════
// CONTEXT MENU (Right-click to check)
// ═══════════════════════════════════════════════════════════════

chrome.runtime.onInstalled.addListener(() => {
    chrome.contextMenus.create({
        id: 'veritas-check-selection',
        title: 'Verify with Veritas',
        contexts: ['selection']
    });
});

chrome.contextMenus.onClicked.addListener((info, tab) => {
    if (info.menuItemId === 'veritas-check-selection') {
        const selectedText = info.selectionText;

        // Send to content script for verification
        chrome.tabs.sendMessage(tab.id, {
            type: 'VERIFY_SELECTION',
            text: selectedText
        });
    }
});

console.log('[Veritas] Background service worker started');
