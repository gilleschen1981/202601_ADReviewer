/**
 * ADReviewer PDF Viewer with SVG Overlay Highlighting
 */

// PDF.js worker setup
pdfjsLib.GlobalWorkerOptions.workerSrc = 'https://cdnjs.cloudflare.com/ajax/libs/pdf.js/3.11.174/pdf.worker.min.js';

// Global state
let currentReviewData = null;
let currentPdfDoc = null;
let currentPageNum = 1;
let totalPages = 0;
let pageScale = 1.0;

// Initialize on page load
document.addEventListener('DOMContentLoaded', function() {
    initializeUpload();
    loadReviewsList();
    setupPagination();
    setupZoomControls();
});

/**
 * Initialize file upload functionality
 */
function initializeUpload() {
    const uploadArea = document.getElementById('uploadArea');
    const fileInput = document.getElementById('fileInput');

    // Click to upload
    uploadArea.addEventListener('click', () => fileInput.click());

    // File selected
    fileInput.addEventListener('change', (e) => {
        if (e.target.files.length > 0) {
            uploadPDF(e.target.files[0]);
        }
    });

    // Drag and drop
    uploadArea.addEventListener('dragover', (e) => {
        e.preventDefault();
        uploadArea.classList.add('drag-over');
    });

    uploadArea.addEventListener('dragleave', () => {
        uploadArea.classList.remove('drag-over');
    });

    uploadArea.addEventListener('drop', (e) => {
        e.preventDefault();
        uploadArea.classList.remove('drag-over');

        if (e.dataTransfer.files.length > 0) {
            const file = e.dataTransfer.files[0];
            if (file.type === 'application/pdf') {
                uploadPDF(file);
            } else {
                showToast('请上传PDF文件', 'error');
            }
        }
    });
}

/**
 * Upload PDF file and start review
 */
async function uploadPDF(file) {
    const uploadStatus = document.getElementById('uploadStatus');
    uploadStatus.classList.remove('hidden');

    const formData = new FormData();
    formData.append('file', file);

    try {
        const response = await fetch('/api/upload', {
            method: 'POST',
            body: formData
        });

        if (!response.ok) {
            throw new Error('上传失败');
        }

        const result = await response.json();
        showToast('审核完成！', 'success');

        // Reload reviews list and load the new review
        await loadReviewsList();
        await loadReview(result.review_id);

    } catch (error) {
        console.error('Upload error:', error);
        showToast('上传失败: ' + error.message, 'error');
    } finally {
        uploadStatus.classList.add('hidden');
        document.getElementById('fileInput').value = '';
    }
}

/**
 * Load list of all reviews
 */
async function loadReviewsList() {
    try {
        const response = await fetch('/api/reviews');
        const reviews = await response.json();

        const reviewsList = document.getElementById('reviewsList');
        reviewsList.innerHTML = '';

        if (reviews.length === 0) {
            reviewsList.innerHTML = '<p class="text-sm text-gray-500 text-center py-4">暂无记录</p>';
            return;
        }

        reviews.forEach(review => {
            const item = createReviewListItem(review);
            reviewsList.appendChild(item);
        });

    } catch (error) {
        console.error('Failed to load reviews:', error);
    }
}

/**
 * Create review list item element
 */
function createReviewListItem(review) {
    const div = document.createElement('div');
    div.className = 'review-item p-3 border rounded-lg';
    div.dataset.reviewId = review.review_id;

    const date = new Date(review.reviewed_at).toLocaleString('zh-CN');
    const issueColor = review.total_issues > 10 ? 'text-red-600' : review.total_issues > 5 ? 'text-yellow-600' : 'text-green-600';

    div.innerHTML = `
        <div class="font-medium text-sm truncate">${review.filename}</div>
        <div class="text-xs text-gray-500 mt-1">${date}</div>
        <div class="flex justify-between items-center mt-2 text-xs">
            <span class="text-gray-600">${review.total_pages} 页</span>
            <span class="${issueColor} font-semibold">${review.total_issues} 个问题</span>
        </div>
    `;

    div.addEventListener('click', () => loadReview(review.review_id));

    return div;
}

/**
 * Load specific review data
 */
async function loadReview(reviewId) {
    try {
        // Remove active state from all review items first
        document.querySelectorAll('.review-item').forEach(item => {
            item.classList.remove('active');
        });

        // Add active state to selected review
        const selectedReview = document.querySelector(`.review-item[data-review-id="${reviewId}"]`);
        if (selectedReview) {
            selectedReview.classList.add('active');
        }

        // Fetch review data
        const response = await fetch(`/api/reviews/${reviewId}`);
        currentReviewData = await response.json();

        // Update UI
        document.getElementById('emptyState').classList.add('hidden');
        document.getElementById('reviewContent').classList.remove('hidden');

        // Update header
        document.getElementById('pdfTitle').textContent = currentReviewData.pdf_filename;
        document.getElementById('reviewDate').textContent = new Date(currentReviewData.reviewed_at).toLocaleString('zh-CN');
        document.getElementById('pageCount').textContent = `${currentReviewData.total_pages} 页`;
        document.getElementById('issueCount').textContent = `${currentReviewData.total_issues} 个问题`;

        // Render issues list
        renderIssuesList(currentReviewData.issues);

        // Load and render PDF
        await loadPDF(reviewId);

    } catch (error) {
        console.error('Failed to load review:', error);
        showToast('加载失败', 'error');
    }
}

/**
 * Render issues list in sidebar
 */
function renderIssuesList(issues) {
    const issuesList = document.getElementById('issuesList');
    issuesList.innerHTML = '';

    if (!issues || issues.length === 0) {
        issuesList.innerHTML = '<p class="text-sm text-gray-500 text-center">未发现问题</p>';
        return;
    }

    issues.forEach((issue, index) => {
        const card = createIssueCard(issue, index);
        issuesList.appendChild(card);
    });
}

/**
 * Create issue card element
 */
function createIssueCard(issue, index) {
    const div = document.createElement('div');
    div.className = 'issue-card bg-white p-3 rounded-lg border tooltip-trigger';
    div.dataset.issueIndex = index;
    div.dataset.page = issue.page;

    const scoreClass = issue.score >= 8 ? 'score-high' : issue.score >= 4 ? 'score-medium' : 'score-low';

    // Create card structure
    div.innerHTML = `
        <div class="flex justify-between items-start mb-2">
            <h4 class="font-semibold text-sm">${issue.rule_name}</h4>
            <span class="px-2 py-1 rounded text-xs font-medium ${scoreClass}">${issue.score}</span>
        </div>
        <p class="text-xs text-gray-600 mb-2">第 ${issue.page} 页，第 ${issue.line} 行</p>
        <p class="text-xs text-gray-700 mb-2">${truncate(issue.object_content, 50)}</p>
        <p class="text-xs text-gray-500">${truncate(issue.issue_description, 80)}</p>
    `;

    // Add formatted tooltip for the entire card
    const tooltipContent = formatIssueTooltip(issue);
    div.addEventListener('mouseenter', () => showTooltip(div, tooltipContent, true));
    div.addEventListener('mouseleave', hideTooltip);

    div.addEventListener('click', () => {
        // Remove active state from all issue cards
        document.querySelectorAll('.issue-card').forEach(card => card.classList.remove('active'));

        // Add active state to clicked card
        div.classList.add('active');

        // Navigate to issue page
        if (currentPageNum !== issue.page) {
            currentPageNum = issue.page;
            renderPage(currentPageNum);
        }

        // Highlight only this specific issue
        highlightIssue(index);
    });

    return div;
}

/**
 * Load and display PDF
 */
async function loadPDF(reviewId) {
    try {
        const pdfUrl = `/api/reviews/${reviewId}/pdf`;
        console.log('Loading PDF from:', pdfUrl);

        const loadingTask = pdfjsLib.getDocument({
            url: pdfUrl,
            withCredentials: false,
            isEvalSupported: false
        });

        loadingTask.onProgress = function(progressData) {
            console.log('PDF loading progress:', progressData.loaded, '/', progressData.total);
        };

        currentPdfDoc = await loadingTask.promise;
        totalPages = currentPdfDoc.numPages;
        console.log('PDF loaded successfully, total pages:', totalPages);

        document.getElementById('totalPages').textContent = totalPages;
        currentPageNum = 1;

        await renderPage(currentPageNum);

    } catch (error) {
        console.error('Failed to load PDF:', error);
        console.error('Error details:', error.message, error.name);
        showToast('PDF加载失败: ' + error.message, 'error');
    }
}

/**
 * Render specific PDF page
 */
async function renderPage(pageNum) {
    if (!currentPdfDoc) {
        console.error('No PDF document loaded');
        return;
    }

    try {
        console.log('Rendering page:', pageNum);
        const page = await currentPdfDoc.getPage(pageNum);
        const canvas = document.getElementById('pdfCanvas');
        const context = canvas.getContext('2d');

        if (!canvas || !context) {
            console.error('Canvas or context not found');
            return;
        }

        const viewport = page.getViewport({ scale: pageScale });
        console.log('Viewport size:', viewport.width, 'x', viewport.height);

        canvas.height = viewport.height;
        canvas.width = viewport.width;

        const renderContext = {
            canvasContext: context,
            viewport: viewport
        };

        await page.render(renderContext).promise;
        console.log('Page rendered successfully');

        // Update page number display
        document.getElementById('currentPage').textContent = pageNum;

        // Update pagination buttons
        document.getElementById('prevPage').disabled = pageNum <= 1;
        document.getElementById('nextPage').disabled = pageNum >= totalPages;

        // Render highlights for current page
        renderHighlights(pageNum, viewport);

    } catch (error) {
        console.error('Failed to render page:', error);
        console.error('Error details:', error.message, error.stack);
        showToast('页面渲染失败', 'error');
    }
}

/**
 * Render SVG highlights for issues on current page
 */
function renderHighlights(pageNum, viewport) {
    const svg = document.getElementById('highlightLayer');
    const canvas = document.getElementById('pdfCanvas');

    // Clear previous highlights
    svg.innerHTML = '';

    // SVG必须与Canvas保持完全相同的尺寸和坐标系统
    // 设置SVG的width和height属性与canvas完全一致
    svg.setAttribute('width', viewport.width);
    svg.setAttribute('height', viewport.height);
    svg.setAttribute('viewBox', `0 0 ${viewport.width} ${viewport.height}`);

    // 清除之前可能设置的style，让SVG以原始尺寸显示
    svg.style.width = '';
    svg.style.height = '';

    if (!currentReviewData || !currentReviewData.issues) return;

    // Filter issues for current page
    const pageIssues = currentReviewData.issues.filter(issue => issue.page === pageNum && issue.bbox);

    pageIssues.forEach((issue) => {
        const bbox = issue.bbox; // [x0, y0, x1, y1] - pymupdf already uses canvas coordinates (origin at top-left)

        // pymupdf bbox format: (x0, y0) is top-left, (x1, y1) is bottom-right
        // This already matches Canvas coordinate system, so we just need to scale
        const x = bbox[0] * pageScale;
        const y = bbox[1] * pageScale; // y0 is already the top in canvas coordinates
        const width = (bbox[2] - bbox[0]) * pageScale;
        const height = (bbox[3] - bbox[1]) * pageScale;

        console.log(`Highlight box: x=${x}, y=${y}, w=${width}, h=${height}, scale=${pageScale}`);

        // Create SVG rectangle (initially hidden)
        const rect = document.createElementNS('http://www.w3.org/2000/svg', 'rect');
        rect.setAttribute('x', x);
        rect.setAttribute('y', y);
        rect.setAttribute('width', width);
        rect.setAttribute('height', height);
        rect.classList.add('highlight-rect');
        rect.classList.add('hidden-highlight'); // Add this class to hide by default
        rect.dataset.issueIndex = currentReviewData.issues.indexOf(issue);

        // Click handler
        rect.addEventListener('click', () => {
            highlightIssue(rect.dataset.issueIndex);
        });

        svg.appendChild(rect);
    });
}

/**
 * Highlight specific issue
 */
function highlightIssue(issueIndex) {
    // Remove all highlights (hide all and remove active state)
    document.querySelectorAll('.highlight-rect').forEach(rect => {
        rect.classList.remove('active');
        rect.classList.add('hidden-highlight');
    });

    // Show and highlight only the selected issue
    document.querySelectorAll(`.highlight-rect[data-issue-index="${issueIndex}"]`).forEach(rect => {
        rect.classList.remove('hidden-highlight');
        rect.classList.add('active');
    });
}

/**
 * Setup pagination buttons
 */
function setupPagination() {
    document.getElementById('prevPage').addEventListener('click', () => {
        if (currentPageNum > 1) {
            currentPageNum--;
            renderPage(currentPageNum);
        }
    });

    document.getElementById('nextPage').addEventListener('click', () => {
        if (currentPageNum < totalPages) {
            currentPageNum++;
            renderPage(currentPageNum);
        }
    });
}

/**
 * Setup zoom controls
 */
function setupZoomControls() {
    const zoomInBtn = document.getElementById('zoomIn');
    const zoomOutBtn = document.getElementById('zoomOut');
    const zoomLevel = document.getElementById('zoomLevel');

    // Update zoom level display
    const updateZoomDisplay = () => {
        const percentage = Math.round((pageScale / 1.5) * 100);
        zoomLevel.textContent = percentage + '%';
    };

    // Zoom in
    zoomInBtn.addEventListener('click', () => {
        if (pageScale < 6.0) {
            pageScale += 0.5;
            console.log('Zoom in: new scale =', pageScale);
            updateZoomDisplay();
            if (currentPdfDoc) {
                renderPage(currentPageNum);
            }
        }
    });

    // Zoom out
    zoomOutBtn.addEventListener('click', () => {
        if (pageScale > 0.5) {
            pageScale -= 0.5;
            console.log('Zoom out: new scale =', pageScale);
            updateZoomDisplay();
            if (currentPdfDoc) {
                renderPage(currentPageNum);
            }
        }
    });

    // Initialize display
    updateZoomDisplay();
}

/**
 * Show toast notification
 */
function showToast(message, type = 'success') {
    const toast = document.createElement('div');
    toast.className = `toast ${type}`;
    toast.textContent = message;

    document.body.appendChild(toast);

    setTimeout(() => {
        toast.remove();
    }, 3000);
}

/**
 * Truncate text helper
 */
function truncate(text, maxLength) {
    if (!text) return '';
    return text.length > maxLength ? text.substring(0, maxLength) + '...' : text;
}

/**
 * Show tooltip
 */
function showTooltip(element, content, isHtml = false) {
    const tooltip = document.getElementById('customTooltip');

    if (isHtml) {
        tooltip.innerHTML = content;
    } else {
        tooltip.textContent = content;
    }

    tooltip.classList.add('show');

    // Position tooltip
    const rect = element.getBoundingClientRect();

    // Wait for tooltip to render to get accurate size
    setTimeout(() => {
        const tooltipRect = tooltip.getBoundingClientRect();

        // Calculate horizontal position (centered on element)
        let left = rect.left + (rect.width / 2) - (tooltipRect.width / 2);

        // Ensure tooltip doesn't go off screen horizontally
        if (left < 10) {
            left = 10;
        } else if (left + tooltipRect.width > window.innerWidth - 10) {
            left = window.innerWidth - tooltipRect.width - 10;
        }

        // Calculate vertical position
        const spaceAbove = rect.top;
        const spaceBelow = window.innerHeight - rect.bottom;

        if (spaceAbove > tooltipRect.height + 20 || spaceAbove > spaceBelow) {
            // Show above
            tooltip.style.top = (rect.top - tooltipRect.height - 10) + 'px';
            tooltip.classList.add('tooltip-top');
            tooltip.classList.remove('tooltip-bottom');
        } else {
            // Show below
            tooltip.style.top = (rect.bottom + 10) + 'px';
            tooltip.classList.add('tooltip-bottom');
            tooltip.classList.remove('tooltip-top');
        }

        tooltip.style.left = left + 'px';
    }, 0);
}

/**
 * Hide tooltip
 */
function hideTooltip() {
    const tooltip = document.getElementById('customTooltip');
    tooltip.classList.remove('show');
}

/**
 * Format issue details for tooltip
 */
function formatIssueTooltip(issue) {
    const escapeHtml = (text) => {
        if (!text) return '';
        const div = document.createElement('div');
        div.textContent = text;
        return div.innerHTML;
    };

    return `
        <div class="tooltip-content">
            <div class="tooltip-section">
                <strong>Target:</strong>
                <div class="tooltip-text">${escapeHtml(issue.object_content)}</div>
            </div>
            <div class="tooltip-section">
                <strong>Issue:</strong>
                <div class="tooltip-text">${escapeHtml(issue.issue_description)}</div>
            </div>
            <div class="tooltip-section">
                <strong>Suggestion:</strong>
                <div class="tooltip-text">${escapeHtml(issue.suggested_modification)}</div>
            </div>
        </div>
    `;
}

/**
 * Add tooltip to element if text is truncated
 */
function addTooltipIfTruncated(element, fullText, maxLength) {
    if (!fullText || fullText.length <= maxLength) {
        return;
    }

    element.classList.add('tooltip-trigger');
    element.addEventListener('mouseenter', () => showTooltip(element, fullText));
    element.addEventListener('mouseleave', hideTooltip);
}
