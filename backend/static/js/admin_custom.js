// Force Light Mode for Apple minimalist styling in Unfold admin
(function() {
    function applyLightMode() {
        // Set valid JSON string for alpine.persist
        try {
            localStorage.setItem('adminTheme', '"light"');
        } catch (e) {
            console.error('Failed to set adminTheme in localStorage', e);
        }
        
        if (document.documentElement.classList.contains('dark')) {
            document.documentElement.classList.remove('dark');
        }
        if (!document.documentElement.classList.contains('light')) {
            document.documentElement.classList.add('light');
        }
    }

    // Run immediately
    applyLightMode();

    // DOM ready
    document.addEventListener('DOMContentLoaded', applyLightMode);
})();
