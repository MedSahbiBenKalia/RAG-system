const form = document.getElementById('queryForm');
const loading = document.getElementById('loading');
const results = document.getElementById('results');

form.addEventListener('submit', async (e) => {
    e.preventDefault();
    
    const query = document.getElementById('query').value;
    
    if (!query.trim()) {
        alert('Please enter a query');
        return;
    }
    
    // Show loading
    loading.style.display = 'block';
    results.innerHTML = '';
    form.querySelector('.btn').disabled = true;
    
    try {
        const response = await fetch('/query', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
            },
            body: JSON.stringify({
                query: query,
            })
        });
        
        const data = await response.json();
        
        if (!response.ok) {
            throw new Error(data.error || 'Request failed');
        }
        
        displayResults(data);
        
    } catch (error) {
        console.error('Error:', error);
        results.innerHTML = `
            <div class="error">
                <strong>Error:</strong> ${error.message}
            </div>
        `;
    } finally {
        loading.style.display = 'none';
        form.querySelector('.btn').disabled = false;
    }
});

function displayResults(data) {
    let html = '';
    
    // Stats
    if (data.metadata) {
        html += `
            <div class="stats-grid">
                <div class="stat-card">
                    <div class="stat-number">${data.metadata.total_results || 0}</div>
                    <div class="stat-label">Résultats trouvés</div>
                </div>
                <div class="stat-card">
                    <div class="stat-number">${data.metadata.processing_time || '0.0'}s</div>
                    <div class="stat-label">Temps de traitement</div>
                </div>
            </div>
        `;
    }
    
    // Main answer
    if (data.answer) {
         const formattedAnswer = data.answer
            .replace(/^### (.*)$/gm, '<h3>$1</h3>')        // headings
            .replace(/^-\s+(.*)$/gm, '<li>$1</li>')        // bullet points
            .replace(/(\n){2,}/g, '<br><br>');            // line breaks

        html += `
            <div class="result-item">
                <div class="result-answer">
                    <ul>${formattedAnswer}</ul>
                </div>
                <div class="result-meta">
                    <div class="meta-item">
                        <span class="meta-label">Généré : </span> ${new Date().toLocaleString()}
                    </div>
                </div>
            </div>
        `;
    }
    
    // Retrieved documents
    if (data.sources && data.sources.length > 0) {
        html += `<h3 style="margin: 20px 0 10px 0; color: #333;">📚 Source Documents:</h3>`;
        
        console.log('Retrieved sources:', data.sources);

        data.sources.forEach((source, index) => {
            console.log(`Source ${index + 1}:`, source); // Debug log
            html += `
                <div class="result-item">
                    <div class="result-meta">
                        <div class="meta-item">
                            <span class="meta-label">Document ${index + 1}:</span>
                        </div>
                        <div class="meta-item">
                            <span class="meta-label">Titre:</span> ${source.title || 'N/A'}
                        </div>
                        <div class="meta-item">
                            <span class="meta-label">Section:</span> ${source.section || 'N/A'}
                        </div>
                        <div class="meta-item">
                            <span class="meta-label">Source:</span> ${source.source || 'N/A'}
                        </div>
                        <div class="meta-item">
                            <span class="meta-label">Distance:</span> ${(source.score || 0).toFixed(3)}
                        </div>
                        <div class="sources">
                            <strong>Contenu:</strong><br>
                            ${source.content || source.text || 'Aucun contenu disponible'}
                        </div>
                    </div>
                </div>
            `;
        });
    }
    
    if (!html) {
        html = '<div class="error">Aucun résultat trouvé</div>';
    }
    
    results.innerHTML = html;
}