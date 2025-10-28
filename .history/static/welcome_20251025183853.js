// Welcome Page JavaScript

// Check if user is authenticated
const userData = JSON.parse(sessionStorage.getItem('userData') || '{}');
if (!userData.username) {
    window.location.href = '/';
}

// DOM Elements
const welcomeTitle = document.getElementById('welcomeTitle');
const personalizedSubtitle = document.getElementById('personalizedSubtitle');
const pageTitle = document.getElementById('pageTitle');
const navBrand = document.getElementById('navBrand');
const logoutUserBtn = document.getElementById('logoutUserBtn');

// Initialize the page
document.addEventListener('DOMContentLoaded', function() {
    initializePersonalization();
    setupEventListeners();
});

// Personalize the page content
function initializePersonalization() {
    const username = userData.username || 'User';
    
    // Update page title and headers
    pageTitle.textContent = `${username}'s Medico Portal`;
    welcomeTitle.textContent = `Welcome back, ${username}! 👋`;
    personalizedSubtitle.textContent = `${username}'s Medico Portal - Your personalized dashboard`;
    navBrand.textContent = `🎓 ${username}'s Medico`;
    
    // Update dynamic background based on username
    updatePersonalizedBackground(username);
    
    console.log('Page personalized for:', userData);
}

// Update personalized background
function updatePersonalizedBackground(username) {
    // Create a simple hash from username to generate consistent colors
    let hash = 0;
    for (let i = 0; i < username.length; i++) {
        hash = username.charCodeAt(i) + ((hash << 5) - hash);
    }
    
    // Generate colors based on hash
    const hue1 = Math.abs(hash % 360);
    const hue2 = (hue1 + 60) % 360;
    
    // Apply personalized gradient
    document.body.style.background = `linear-gradient(135deg, hsl(${hue1}, 70%, 60%) 0%, hsl(${hue2}, 70%, 60%) 100%)`;
}

// Setup event listeners
function setupEventListeners() {
    // Logout functionality
    logoutUserBtn.addEventListener('click', logout);
}

// Logout function
function logout() {
    // Clear session data
    sessionStorage.removeItem('userData');
    
    // Show logout message
    showMessage('Logging out... See you soon! 👋', 'success');
    
    // Redirect after delay
    setTimeout(() => {
        window.location.href = '/';
    }, 1500);
}

// Utility functions
function showMessage(message, type) {
    // Create a temporary message element
    const messageEl = document.createElement('div');
    messageEl.className = `message-toast ${type}`;
    messageEl.textContent = message;
    messageEl.style.cssText = `
        position: fixed;
        top: 20px;
        right: 20px;
        background: rgba(255, 255, 255, 0.95);
        backdrop-filter: blur(10px);
        padding: 15px 25px;
        border-radius: 15px;
        box-shadow: 0 10px 25px rgba(0, 0, 0, 0.1);
        border: 1px solid rgba(255, 255, 255, 0.2);
        z-index: 3000;
        font-weight: 600;
        animation: slideInRight 0.3s ease;
        color: ${type === 'success' ? '#2e7d32' : '#c62828'};
    `;
    
    document.body.appendChild(messageEl);
    
    // Auto remove after 3 seconds
    setTimeout(() => {
        messageEl.style.animation = 'slideOutRight 0.3s ease';
        setTimeout(() => {
            if (document.body.contains(messageEl)) {
                document.body.removeChild(messageEl);
            }
        }, 300);
    }, 3000);
}

// Add animation styles
const style = document.createElement('style');
style.textContent = `
    @keyframes slideInRight {
        from { transform: translateX(100%); opacity: 0; }
        to { transform: translateX(0); opacity: 1; }
    }
    
    @keyframes slideOutRight {
        from { transform: translateX(0); opacity: 1; }
        to { transform: translateX(100%); opacity: 0; }
    }
`;
document.head.appendChild(style);

// Log successful initialization
console.log('Welcome page initialized for user:', userData.username);