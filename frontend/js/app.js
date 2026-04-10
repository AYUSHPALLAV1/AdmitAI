const API = 'http://localhost:5000/api';

async function fetchStats() {
    try {
        const res = await fetch(`${API}/stats`);
        const data = await res.json();
        document.getElementById('totalPredictions').innerText = `${data.total_predictions || '3k'}+`;
        document.getElementById('totalColleges').innerText = `${data.total_colleges_in_db || '1k'}+`;
    } catch (e) {
        console.error('Stats fetch failed:', e);
    }
}

async function submitPrediction(event) {
    event.preventDefault();
    const formData = new FormData(event.target);
    const payload = Object.fromEntries(formData.entries());
    
    // Convert numeric fields
    const numericFields = ['gre_score', 'toefl_score', 'cgpa', 'sop_strength', 'lor_strength', 'research', 'university_rating', 'work_experience'];
    numericFields.forEach(field => {
        if (payload[field]) payload[field] = parseFloat(payload[field]);
    });

    try {
        const res = await fetch(`${API}/predict`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify(payload)
        });
        const data = await res.json();
        renderResult(data);
    } catch (e) {
        console.error('Prediction failed:', e);
        alert('Prediction failed: ' + e.message);
    }
}

function renderResult(data) {
    const resultDiv = document.getElementById('predictionResult');
    resultDiv.style.display = 'block';
    
    // Improved placeholder logic for logos and campus images
    const getCollegeLogo = (name) => {
        // pattern: clearbit or similar could work, but let's use a robust academic icon fallback
        return `https://ui-avatars.com/api/?name=${encodeURIComponent(name)}&background=c7ff00&color=1a3a2a&bold=true&rounded=true`;
    };

    const getCollegeImage = (name) => {
        const images = [
            'https://images.unsplash.com/photo-1541339907198-e08756ebafe3?auto=format&fit=crop&q=80&w=400&h=600',
            'https://images.unsplash.com/photo-1523050335456-c6064b3297a1?auto=format&fit=crop&q=80&w=400&h=600',
            'https://images.unsplash.com/photo-1492538368677-f6e0afe31dcc?auto=format&fit=crop&q=80&w=400&h=600',
            'https://images.unsplash.com/photo-1517486808906-6ca8b3f04846?auto=format&fit=crop&q=80&w=400&h=600'
        ];
        const hash = name.split('').reduce((acc, char) => acc + char.charCodeAt(0), 0);
        return images[hash % images.length];
    };

    resultDiv.innerHTML = `
        <div class="verdict-badge verdict-${data.verdict}" data-aos="zoom-in">${data.verdict} Chance</div>
        <h2 style="font-size: 5rem; color: var(--secondary); margin-bottom: 1rem;" data-aos="fade-up">${data.percentage.toFixed(1)}%</h2>
        <p style="color: var(--text-muted); font-weight: 600; text-transform: uppercase; letter-spacing: 2px;" data-aos="fade-up">Admission Probability</p>
        
        <div class="service-grid" style="margin-top: 4rem; text-align: left;">
            <div class="service-card" style="background: white; color: var(--secondary); border: 1px solid #eee;" data-aos="fade-right">
                <div class="hero-tagline" style="margin-bottom: 1rem;">
                    <div class="icon"></div>
                    College Insights
                </div>
                <div style="font-size: 1rem; line-height: 2;">
                    <p><strong>Name:</strong> ${data.college_info.name || 'N/A'}</p>
                    <p><strong>Country:</strong> ${data.college_info.country || 'N/A'}</p>
                    <p><strong>Tuition:</strong> $${data.college_info.tuition_fee_usd_yr || 'N/A'}</p>
                    <p><strong>Source:</strong> <span style="color: var(--primary-dark)">${data.college_source}</span></p>
                </div>
            </div>
            
            <div class="service-card" style="background: var(--secondary); color: white;" data-aos="fade-left">
                <div class="hero-tagline" style="margin-bottom: 1rem;">
                    <div class="icon" style="background: var(--primary);"></div>
                    Improvement Roadmap
                </div>
                <ul style="padding-left: 1.2rem; font-size: 1rem; opacity: 0.9;">
                    ${data.improvement_tips.map(tip => `<li style="margin-bottom: 0.75rem;">${tip}</li>`).join('')}
                </ul>
            </div>
        </div>

        <div style="margin-top: 4rem; height: 350px;" data-aos="fade-up">
            <canvas id="gaugeChart"></canvas>
        </div>

        <!-- New Pill-shaped College Bars (From screenshot) -->
        <div class="pill-grid" data-aos="fade-up">
            ${data.matching_colleges.map((col, i) => `
                <div onclick="showCollegeDetails('${col.name.replace(/'/g, "\\'")}')" class="college-pill" style="cursor: pointer;">
                    <img src="${getCollegeLogo(col.name)}" alt="${col.name} Logo" class="pill-logo">
                    <span class="pill-name">${col.name}</span>
                </div>
            `).join('')}
        </div>

        <h2 style="margin-top: 8rem; color: var(--secondary);" data-aos="fade-up">Explore Recommended Institutions</h2>
        <div class="rec-grid">
            ${data.matching_colleges.map((col, i) => `
                <div onclick="showCollegeDetails('${col.name.replace(/'/g, "\\'")}')" class="rec-card-futuristic" data-aos="fade-up" data-aos-delay="${i * 100}" style="cursor: pointer;">
                    <img src="${col.image_url || getCollegeImage(col.name)}" alt="${col.name}" class="rec-card-img">
                    <div class="rec-card-content">
                        <div class="rec-card-subtitle">
                            <span style="color: var(--primary)">●</span> ${col.country || 'Global'}
                            <span style="color: var(--primary); margin-left: 10px;">●</span> ${col.domain || 'All Domains'}
                        </div>
                        <h3 class="rec-card-title">${col.name}</h3>
                        <p style="font-size: 0.7rem; opacity: 0.6; margin-bottom: 1rem;">QS Rank: #${col.qs_rank || 'N/A'}</p>
                        <div class="rec-card-price">
                            <span>$${col.tuition_fee_usd || 'N/A'} <span style="font-size: 0.7rem; opacity: 0.5;">/yr</span></span>
                            <button class="rec-apply-btn" onclick="event.stopPropagation(); window.open('${col.application_portal || col.website || '#'}')">Apply Now</button>
                        </div>
                    </div>
                </div>
            `).join('')}
        </div>
    `;

    // Gauge Chart with vibrant neon green
    const ctx = document.getElementById('gaugeChart').getContext('2d');
    new Chart(ctx, {
        type: 'doughnut',
        data: {
            datasets: [{
                data: [data.admission_chance, 1 - data.admission_chance],
                backgroundColor: ['#c7ff00', '#f1f1f1'],
                borderWidth: 0,
                borderRadius: 25,
                hoverBackgroundColor: ['#d9ff33', '#f1f1f1']
            }]
        },
        options: {
            circumference: 180,
            rotation: 270,
            cutout: '88%',
            responsive: true,
            maintainAspectRatio: false,
            animation: {
                animateRotate: true,
                animateScale: true,
                duration: 2000,
                easing: 'easeOutQuart'
            },
            plugins: {
                legend: { display: false },
                tooltip: { enabled: false }
            }
        }
    });
    
    // Smooth scroll to result
    resultDiv.scrollIntoView({ behavior: 'smooth' });
    
    // Re-init AOS for new elements
    if (window.AOS) {
        AOS.refresh();
    }
}

async function showCollegeDetails(name) {
    const modal = document.getElementById('collegeModal');
    const content = document.getElementById('modalContent');
    
    // Show loading state
    modal.style.display = 'flex';
    content.innerHTML = `
        <div style="padding: 4rem; text-align: center;">
            <div class="logo-icon" style="margin: 0 auto 2rem; animation: pulse 1.5s infinite;"></div>
            <h3 style="color: var(--primary);">Fetching AI Insights...</h3>
            <p style="opacity: 0.6; margin-top: 1rem;">Querying Gemini for latest data on ${name}</p>
        </div>
    `;

    try {
        const res = await fetch(`${API}/college-details?name=${encodeURIComponent(name)}`);
        const result = await res.json();
        const data = result.data;

        content.innerHTML = `
            <div class="pop-card-header">
                <div class="hero-tagline" style="margin-bottom: 1rem;">
                    <div class="icon"></div>
                    AI-Powered Insights
                </div>
                <h2 style="font-size: 2.5rem; color: var(--primary);">${data.name}</h2>
                <p style="opacity: 0.8; margin-top: 0.5rem;">${data.country} • ${data.domain || 'Multi-disciplinary'}</p>
            </div>
            <div class="pop-card-body">
                <div style="background: rgba(255,255,255,0.03); padding: 1.5rem; border-radius: 1.5rem; border-left: 4px solid var(--primary); margin-bottom: 2rem;">
                    <h4 style="color: var(--primary); margin-bottom: 0.75rem; text-transform: uppercase; font-size: 0.8rem; letter-spacing: 1px;">University Overview</h4>
                    <p style="font-size: 0.95rem; line-height: 1.7; opacity: 0.9;">${data.ai_description || 'No description available at this time.'}</p>
                </div>

                <div class="pop-detail-grid">
                    <div class="pop-detail-item">
                        <div class="pop-detail-label">QS Rank</div>
                        <div class="pop-detail-value">#${data.qs_rank || 'N/A'}</div>
                    </div>
                    <div class="pop-detail-item">
                        <div class="pop-detail-label">Acceptance Rate</div>
                        <div class="pop-detail-value">${data.acceptance_rate_pct || data.acceptance_rate || 'N/A'}%</div>
                    </div>
                    <div class="pop-detail-item">
                        <div class="pop-detail-label">Tuition (Annual)</div>
                        <div class="pop-detail-value">${data.tuition_fee_usd_yr ? '$' + data.tuition_fee_usd_yr : (data.tuition_fee_usd ? '$' + data.tuition_fee_usd : 'N/A')}</div>
                    </div>
                    <div class="pop-detail-item">
                        <div class="pop-detail-label">Living Cost</div>
                        <div class="pop-detail-value">${data.living_cost_usd_mo ? '$' + data.living_cost_usd_mo + '/mo' : 'N/A'}</div>
                    </div>
                </div>
                
                <div style="margin-top: 2.5rem;">
                    <h4 style="color: var(--primary); margin-bottom: 1rem; text-transform: uppercase; font-size: 0.8rem; letter-spacing: 1px;">Top Programs</h4>
                    <div style="display: flex; flex-wrap: wrap; gap: 0.75rem;">
                        ${(data.top_programs || ['General Studies']).map(p => `
                            <span style="background: rgba(255,255,255,0.1); padding: 0.5rem 1rem; border-radius: 2rem; font-size: 0.85rem;">${p}</span>
                        `).join('')}
                    </div>
                </div>

                <div style="margin-top: 3rem; display: flex; gap: 1.5rem;">
                    <button class="btn-primary" style="flex: 1; justify-content: center;" onclick="window.open('${data.application_portal || data.website || '#'}')">Official Portal</button>
                    <button class="btn-secondary" style="flex: 1; justify-content: center;" onclick="closeCollegeModal()">Close</button>
                </div>
            </div>
        `;
    } catch (e) {
        console.error('Failed to fetch college details:', e);
        content.innerHTML = `<div style="padding: 4rem; text-align: center;"><h3>Error loading data</h3><p>${e.message}</p></div>`;
    }
}

function closeCollegeModal() {
    document.getElementById('collegeModal').style.display = 'none';
}

// Close modal on escape key
document.addEventListener('keydown', (e) => {
    if (e.key === 'Escape') closeCollegeModal();
});

// Close modal on click outside
window.onclick = (event) => {
    const modal = document.getElementById('collegeModal');
    if (event.target == modal) closeCollegeModal();
};
