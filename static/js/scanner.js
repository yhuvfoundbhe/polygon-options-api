// Scanner JavaScript functionality

// Pagination state
let currentPage = 1;
let isLoading = false;
let hasMoreData = true;
let allResults = [];
let currentScanParams = null;

document.addEventListener('DOMContentLoaded', function() {
    const scannerForm = document.getElementById('scannerForm');
    const scanButton = document.getElementById('scanButton');
    const loadingIndicator = document.getElementById('loadingIndicator');

    // Form submission handling with pagination
    if (scannerForm) {
        scannerForm.addEventListener('submit', function(e) {
            e.preventDefault(); // Prevent default form submission
            
            console.log('Form submitted'); // Debug log

            // Reset pagination state
            currentPage = 1;
            isLoading = false;
            hasMoreData = true;
            allResults = [];

            // Clear previous results and session cache
            clearResults();
            clearSessionCache();

            // Get form data
            try {
                currentScanParams = {
                    tickers: document.getElementById('tickers').value.trim().split('\n').filter(t => t.trim()),
                    start_date: document.getElementById('start_date').value,
                    end_date: document.getElementById('end_date').value,
                    multiplier: parseFloat(document.getElementById('multiplier').value),
                    close_power: parseFloat(document.getElementById('close_power').value),
                    lod_min: parseFloat(document.getElementById('lod_min').value),
                    lod_max: parseFloat(document.getElementById('lod_max').value),
                    ood_min: parseFloat(document.getElementById('ood_min').value),
                    ood_max: parseFloat(document.getElementById('ood_max').value),
                    cod_min: parseFloat(document.getElementById('cod_min').value),
                    cod_max: parseFloat(document.getElementById('cod_max').value),
                    overnight_mode: document.getElementById('overnightMode').checked
                };
                
                console.log('Scan parameters:', currentScanParams); // Debug log
            } catch (error) {
                console.error('Error parsing form data:', error);
                showAlert('Error reading form data. Please check your inputs.', 'danger');
                return;
            }

            // Show loading indicator and results section
            if (loadingIndicator) {
                loadingIndicator.style.display = 'block';
            }

            const resultsSection = document.getElementById('resultsSection');
            if (resultsSection) {
                resultsSection.style.display = 'block';
            }

            // Update button state
            if (scanButton) {
                scanButton.disabled = true;
                scanButton.innerHTML = '<i class="fas fa-spinner fa-spin me-2"></i>Scanning...';
            }

            // Start loading first page
            loadMoreResults();

            // Scroll to loading indicator
            if (loadingIndicator) {
                loadingIndicator.scrollIntoView({ behavior: 'smooth' });
            }
        });
    }

    // Table sorting functionality
    const table = document.getElementById('resultsTable');
    if (table) {
        const headers = table.querySelectorAll('.sortable');

        headers.forEach(header => {
            header.style.cursor = 'pointer';
            header.addEventListener('click', function() {
                const column = parseInt(this.dataset.column);
                sortTable(table, column);
            });
        });
    }

    // Auto-set date defaults if empty
    const today = new Date();
    const thirtyDaysAgo = new Date(today.getTime() - (30 * 24 * 60 * 60 * 1000));

    const startDateInput = document.getElementById('start_date');
    const endDateInput = document.getElementById('end_date');

    if (startDateInput && !startDateInput.value) {
        startDateInput.value = thirtyDaysAgo.toISOString().split('T')[0];
    }

    if (endDateInput && !endDateInput.value) {
        endDateInput.value = today.toISOString().split('T')[0];
    }

    // Setup infinite scroll
    setupInfiniteScroll();
});

// Load more results function
function loadMoreResults() {
    if (isLoading || !hasMoreData || !currentScanParams) {
        return;
    }

    isLoading = true;

    // Show scroll loading indicator
    const scrollLoader = document.getElementById('scrollLoadingIndicator');
    if (scrollLoader) {
        scrollLoader.style.display = 'block';
    }

    // Prepare request data for our Polygon API
    const requestData = {
        tickers: currentScanParams.tickers,
        start_date: currentScanParams.start_date,
        end_date: currentScanParams.end_date,
        multiplier: currentScanParams.multiplier,
        close_power: currentScanParams.close_power,
        lod_min: currentScanParams.lod_min,
        lod_max: currentScanParams.lod_max,
        ood_min: currentScanParams.ood_min,
        ood_max: currentScanParams.ood_max,
        cod_min: currentScanParams.cod_min,
        cod_max: currentScanParams.cod_max
    };

    // Make API call to our Polygon API
    fetch('/api/scan-options', {
        method: 'POST',
        headers: {
            'Content-Type': 'application/json',
        },
        body: JSON.stringify(requestData)
    })
    .then(response => {
        console.log('Raw response status:', response.status);
        console.log('Raw response headers:', response.headers);
        
        if (!response.ok) {
            return response.text().then(text => {
                console.error('Error response body:', text);
                throw new Error(`HTTP ${response.status}: ${text}`);
            });
        }
        
        return response.text().then(text => {
            console.log('Raw response text (first 500 chars):', text.substring(0, 500));
            try {
                return JSON.parse(text);
            } catch (parseError) {
                console.error('JSON parse error:', parseError);
                console.error('Response text:', text);
                throw new Error(`Failed to parse JSON response: ${parseError.message}`);
            }
        });
    })
    .then(data => {
        console.log('Parsed API Response:', data);
        
        if (!data || typeof data !== 'object') {
            throw new Error('Invalid response: not an object');
        }
        
        if (data.status === 'error') {
            throw new Error(data.message || 'Unknown error from server');
        }

        // Check for results array
        const results = data.results || [];
        if (!Array.isArray(results)) {
            console.warn('Results is not an array:', results);
            throw new Error('Invalid response format: results is not an array');
        }

        console.log(`Processing ${results.length} results from server`);

        // Transform results to match frontend expectations
        const transformedResults = [];
        
        for (let i = 0; i < results.length; i++) {
            const result = results[i];
            try {
                const transformed = {
                    'Ticker': String(result.ticker || 'N/A'),
                    'Date': String(result.date || 'N/A'),
                    'Open (OOD)': Number(result.open) || 0,
                    'Low (LOD)': Number(result.low) || 0,
                    'Close (COD)': Number(result.close) || 0,
                    'High (HOD)': Number(result.high) || 0,
                    'COD / LOD': Number(result.close_low_ratio || 0).toFixed(4),
                    'HOD / (HOD - COD)': Number(result.close_power || 0).toFixed(4)
                };
                transformedResults.push(transformed);
            } catch (e) {
                console.error(`Error transforming result ${i}:`, e, result);
                // Continue with other results
            }
        }

        console.log(`Successfully transformed ${transformedResults.length} results`);

        // Add new results to the table
        addResultsToTable(transformedResults);

        // Update pagination state
        currentPage++;
        hasMoreData = false; // Our API returns all results at once
        allResults = allResults.concat(transformedResults);

        // Update UI counters
        updateResultsCount();
        updatePaginationStatus(transformedResults.length, transformedResults.length, transformedResults.length);

        // Check if scan is complete and show appropriate message
        if (transformedResults.length === 0) {
            showAlert('Scan completed, but no options matched your criteria. Try adjusting your filter parameters.', 'warning');
        } else {
            showAlert(`Scan completed! Found ${transformedResults.length} matching options.`, 'success');
        }

        // Hide loading indicators
        const loadingIndicator = document.getElementById('loadingIndicator');
        const scrollLoader = document.getElementById('scrollLoadingIndicator');

        if (loadingIndicator) loadingIndicator.style.display = 'none';
        if (scrollLoader) scrollLoader.style.display = 'none';

        // Re-enable scan button
        const scanButton = document.getElementById('scanButton');
        if (scanButton) {
            scanButton.disabled = false;
            scanButton.innerHTML = '<i class="fas fa-search me-2"></i>Start Scan';
        }

        // Show download button if we have results
        if (allResults.length > 0) {
            const downloadBtn = document.getElementById('downloadBtn');
            if (downloadBtn) downloadBtn.style.display = 'inline-block';
        }

    })
    .catch(error => {
        console.error('Error loading more results:', error);
        console.error('Error stack:', error.stack);
        
        // Show user-friendly error message
        let errorMessage = 'An error occurred while scanning options.';
        if (error.message) {
            errorMessage = `Error: ${error.message}`;
        }
        
        showAlert(errorMessage, 'danger');

        // Hide loading indicators
        const loadingIndicator = document.getElementById('loadingIndicator');
        const scrollLoader = document.getElementById('scrollLoadingIndicator');

        if (loadingIndicator) loadingIndicator.style.display = 'none';
        if (scrollLoader) scrollLoader.style.display = 'none';

        // Re-enable scan button
        const scanButton = document.getElementById('scanButton');
        if (scanButton) {
            scanButton.disabled = false;
            scanButton.innerHTML = '<i class="fas fa-search me-2"></i>Start Scan';
        }
    })
    .finally(() => {
        isLoading = false;
    });
}

// Add results to table
function addResultsToTable(results) {
    const tbody = document.getElementById('resultsTableBody');
    if (!tbody) {
        console.error('Results table body not found');
        return;
    }

    console.log(`Adding ${results.length} rows to table`);

    results.forEach((result, index) => {
        try {
            const row = document.createElement('tr');
            
            // Ensure all values are properly formatted with safe fallbacks
            const ticker = String(result.Ticker || 'N/A');
            const date = String(result.Date || 'N/A');
            const open = Number(result['Open (OOD)']) || 0;
            const low = Number(result['Low (LOD)']) || 0;
            const close = Number(result['Close (COD)']) || 0;
            const high = Number(result['High (HOD)']) || 0;
            const codLod = String(result['COD / LOD'] || '0.0000');
            const closePower = String(result['HOD / (HOD - COD)'] || '0.0000');
            
            // Create safe HTML content
            row.innerHTML = `
                <td><code>${escapeHtml(ticker)}</code></td>
                <td>${escapeHtml(date)}</td>
                <td>$${open.toFixed(2)}</td>
                <td>$${low.toFixed(2)}</td>
                <td>$${close.toFixed(2)}</td>
                <td>$${high.toFixed(2)}</td>
                <td><span class="badge bg-info">${escapeHtml(codLod)}</span></td>
                <td><span class="badge bg-warning">${escapeHtml(closePower)}</span></td>
            `;
            tbody.appendChild(row);
        } catch (e) {
            console.error(`Error creating table row ${index}:`, e, result);
            // Continue with other rows
        }
    });
    
    console.log(`Table now has ${tbody.children.length} rows`);
}

// Helper function to escape HTML
function escapeHtml(text) {
    const div = document.createElement('div');
    div.textContent = text;
    return div.innerHTML;
}

// Setup infinite scroll
function setupInfiniteScroll() {
    let scrollTimeout;

    window.addEventListener('scroll', function() {
        // Debounce scroll events
        clearTimeout(scrollTimeout);
        scrollTimeout = setTimeout(function() {

            // Check if user is near bottom of page
            const scrollTop = window.pageYOffset || document.documentElement.scrollTop;
            const windowHeight = window.innerHeight;
            const documentHeight = document.documentElement.scrollHeight;

            // Trigger when user is within 300px of bottom
            if (scrollTop + windowHeight >= documentHeight - 300) {
                loadMoreResults();
            }
        }, 100);
    });
}

// Update results count
function updateResultsCount() {
    const resultsCount = document.getElementById('resultsCount');
    if (resultsCount) {
        resultsCount.textContent = allResults.length;
    }
}

// Update pagination status
function updatePaginationStatus(processed, total, filteredThisBatch) {
    const statusDiv = document.getElementById('paginationStatus');
    const currentCount = document.getElementById('currentCount');
    const totalCount = document.getElementById('totalCount');

    if (statusDiv && currentCount && totalCount) {
        currentCount.textContent = processed;
        totalCount.textContent = total;
        statusDiv.style.display = 'block';

        // Add info about filtered results if available
        if (filteredThisBatch !== undefined) {
            const statusText = statusDiv.querySelector('small');
            if (statusText) {
                statusText.innerHTML = `Showing <span id="currentCount">${processed}</span> of <span id="totalCount">${total}</span> total options processed (loaded ${filteredThisBatch} matching results this batch)`;
            }
        }
    }
}

// Clear results function
function clearResults() {
    // Reset state
    currentPage = 1;
    isLoading = false;
    hasMoreData = true;
    allResults = [];
    currentScanParams = null;

    // Clear table
    const tbody = document.getElementById('resultsTableBody');
    if (tbody) {
        tbody.innerHTML = '';
    }

    // Hide results section
    const resultsSection = document.getElementById('resultsSection');
    if (resultsSection) {
        resultsSection.style.display = 'none';
    }

    // Hide download button
    const downloadBtn = document.getElementById('downloadBtn');
    if (downloadBtn) {
        downloadBtn.style.display = 'none';
    }

    // Update counters
    updateResultsCount();

    // Hide pagination status
    const statusDiv = document.getElementById('paginationStatus');
    if (statusDiv) {
        statusDiv.style.display = 'none';
    }
}

// Clear session cache for a fresh scan
function clearSessionCache() {
    fetch('/api/clear-cache', {
        method: 'POST',
        headers: {
            'Content-Type': 'application/json',
        }
    }).catch(error => {
        console.log('Cache clear warning:', error);
        // Non-critical error, continue with scan
    });
}

function sortTable(table, column) {
    const tbody = table.querySelector('tbody');
    const rows = Array.from(tbody.querySelectorAll('tr'));

    // Determine sort direction
    const header = table.querySelector(`th[data-column="${column}"]`);
    const currentDirection = header.dataset.sortDirection || 'asc';
    const newDirection = currentDirection === 'asc' ? 'desc' : 'asc';

    // Clear all sort indicators
    table.querySelectorAll('th .fas.fa-sort-up, th .fas.fa-sort-down').forEach(icon => {
        icon.className = 'fas fa-sort ms-1';
    });

    // Set new sort indicator
    const sortIcon = header.querySelector('.fas.fa-sort');
    if (sortIcon) {
        sortIcon.className = `fas fa-sort-${newDirection === 'asc' ? 'up' : 'down'} ms-1`;
    }

    header.dataset.sortDirection = newDirection;

    // Sort rows
    rows.sort((a, b) => {
        const aValue = getCellValue(a, column);
        const bValue = getCellValue(b, column);

        // Handle numeric values
        if (!isNaN(aValue) && !isNaN(bValue)) {
            return newDirection === 'asc' ? aValue - bValue : bValue - aValue;
        }

        // Handle string values
        return newDirection === 'asc' ? 
            aValue.localeCompare(bValue) : 
            bValue.localeCompare(aValue);
    });

    // Re-append sorted rows
    rows.forEach(row => tbody.appendChild(row));
}

function getCellValue(row, column) {
    const cell = row.children[column];
    let value = cell.textContent.trim();

    // Remove currency symbols and extract numeric values
    value = value.replace(/[$,]/g, '');

    // Check if it's a numeric value
    const numValue = parseFloat(value);
    return isNaN(numValue) ? value : numValue;
}

function resetForm() {
    const form = document.getElementById('scannerForm');
    if (form) {
        form.reset();

        // Reset dates to defaults
        const today = new Date();
        const thirtyDaysAgo = new Date(today.getTime() - (30 * 24 * 60 * 60 * 1000));

        document.getElementById('start_date').value = thirtyDaysAgo.toISOString().split('T')[0];
        document.getElementById('end_date').value = today.toISOString().split('T')[0];

        // Reset to relaxed trading default values for better results
        document.getElementById('tickers').value = 'O:AAPL250117C00200000\nO:MSFT250117C00400000\nO:TSLA250117C00250000\nO:NVDA250117C00120000\nO:GOOGL250117C00150000';
        document.getElementById('multiplier').value = '2.5';
        document.getElementById('close_power').value = '1.0';
        document.getElementById('lod_min').value = '1.01';
        document.getElementById('lod_max').value = '2.00';
        document.getElementById('ood_min').value = '0.80';
        document.getElementById('ood_max').value = '1.50';
        document.getElementById('cod_min').value = '0.01';
        document.getElementById('cod_max').value = '100.00';
    }
}

function saveParameters() {
    try {
        const parameters = {
            tickers: document.getElementById('tickers').value,
            start_date: document.getElementById('start_date').value,
            end_date: document.getElementById('end_date').value,
            multiplier: document.getElementById('multiplier').value,
            close_power: document.getElementById('close_power').value,
            lod_min: document.getElementById('lod_min').value,
            lod_max: document.getElementById('lod_max').value,
            ood_min: document.getElementById('ood_min').value,
            ood_max: document.getElementById('ood_max').value,
            cod_min: document.getElementById('cod_min').value,
            cod_max: document.getElementById('cod_max').value,
            saved_at: new Date().toISOString()
        };

        localStorage.setItem('scanner_parameters', JSON.stringify(parameters));

        // Show success message
        showAlert('Parameters saved successfully!', 'success');

    } catch (error) {
        console.error('Error saving parameters:', error);
        showAlert('Error saving parameters. Please try again.', 'danger');
    }
}

function loadParameters() {
    try {
        const savedParams = localStorage.getItem('scanner_parameters');

        if (!savedParams) {
            showAlert('No saved parameters found.', 'warning');
            return;
        }

        const parameters = JSON.parse(savedParams);

        // Load all saved values into form fields
        if (parameters.tickers !== undefined) document.getElementById('tickers').value = parameters.tickers;
        if (parameters.start_date !== undefined) document.getElementById('start_date').value = parameters.start_date;
        if (parameters.end_date !== undefined) document.getElementById('end_date').value = parameters.end_date;
        if (parameters.multiplier !== undefined) document.getElementById('multiplier').value = parameters.multiplier;
        if (parameters.close_power !== undefined) document.getElementById('close_power').value = parameters.close_power;
        if (parameters.lod_min !== undefined) document.getElementById('lod_min').value = parameters.lod_min;
        if (parameters.lod_max !== undefined) document.getElementById('lod_max').value = parameters.lod_max;
        if (parameters.ood_min !== undefined) document.getElementById('ood_min').value = parameters.ood_min;
        if (parameters.ood_max !== undefined) document.getElementById('ood_max').value = parameters.ood_max;
        if (parameters.cod_min !== undefined) document.getElementById('cod_min').value = parameters.cod_min;
        if (parameters.cod_max !== undefined) document.getElementById('cod_max').value = parameters.cod_max;

        // Show success message with save date
        const savedDate = parameters.saved_at ? new Date(parameters.saved_at).toLocaleString() : 'Unknown';
        showAlert(`Parameters loaded successfully! (Saved: ${savedDate})`, 'success');

    } catch (error) {
        console.error('Error loading parameters:', error);
        showAlert('Error loading parameters. Please try again.', 'danger');
    }
}

function showAlert(message, type) {
    // Create alert element
    const alertDiv = document.createElement('div');
    alertDiv.className = `alert alert-${type} alert-dismissible fade show`;
    alertDiv.innerHTML = `
        <i class="fas fa-${type === 'success' ? 'check-circle' : type === 'warning' ? 'exclamation-triangle' : 'info-circle'} me-2"></i>
        ${message}
        <button type="button" class="btn-close" data-bs-dismiss="alert"></button>
    `;

    // Insert alert at the top of the container more safely
    const container = document.querySelector('.container');
    if (container) {
        const firstChild = container.firstElementChild;
        if (firstChild) {
            container.insertBefore(alertDiv, firstChild);
        } else {
            container.appendChild(alertDiv);
        }
    }

    // Auto-dismiss after 3 seconds
    setTimeout(() => {
        if (alertDiv.parentNode) {
            alertDiv.remove();
        }
    }, 3000);
}

// Auto-dismiss alerts after 5 seconds
document.addEventListener('DOMContentLoaded', function() {
    const alerts = document.querySelectorAll('.alert:not(.alert-dismissible)');
    alerts.forEach(alert => {
        setTimeout(() => {
            if (alert.parentNode) {
                alert.remove();
            }
        }, 5000);
    });
});

// Global error handler for unhandled promise rejections
window.addEventListener('unhandledrejection', function(event) {
    console.error('Unhandled promise rejection:', event.reason);
    
    // Show user-friendly error message
    showAlert('An unexpected error occurred. Please check the console for details.', 'danger');
    
    // Prevent the default browser behavior
    event.preventDefault();
});

// Form validation
function validateForm() {
    const tickers = document.getElementById('tickers').value.trim();
    const startDate = document.getElementById('start_date').value;
    const endDate = document.getElementById('end_date').value;

    if (!tickers) {
        alert('Please enter at least one ticker symbol.');
        return false;
    }

    if (!startDate || !endDate) {
        alert('Please select both start and end dates.');
        return false;
    }

    if (new Date(startDate) > new Date(endDate)) {
        alert('Start date must be before end date.');
        return false;
    }

    return true;
}

// Add form validation on submit
document.addEventListener('DOMContentLoaded', function() {
    const form = document.getElementById('scannerForm');
    if (form) {
        form.addEventListener('submit', function(e) {
            if (!validateForm()) {
                e.preventDefault();
                return false;
            }
        });
    }
});