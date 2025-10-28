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
const navLinks = document.querySelectorAll('.nav-link');
const contentSections = document.querySelectorAll('.content-section');

// Profile elements
const profileUsername = document.getElementById('profileUsername');
const profileRole = document.getElementById('profileRole');
const profileId = document.getElementById('profileId');
const userAvatar = document.getElementById('userAvatar');
const detailRole = document.getElementById('detailRole');
const memberSince = document.getElementById('memberSince');
const lastLogin = document.getElementById('lastLogin');

// Initialize the page
document.addEventListener('DOMContentLoaded', function() {
    initializePersonalization();
    setupNavigation();
    setupEventListeners();
    updateLastLogin();
});

// Personalize the page content
function initializePersonalization() {
    const username = userData.username || 'User';
    const role = userData.role || 'student';
    const userId = userData.id || '000';
    
    // Update page title and headers
    pageTitle.textContent = `${username}'s Medico Portal`;
    welcomeTitle.textContent = `Welcome back, ${username}! 👋`;
    personalizedSubtitle.textContent = `${username}'s Medico Portal - Your personalized dashboard`;
    navBrand.textContent = `🎓 ${username}'s Medico`;
    
    // Update profile information
    profileUsername.textContent = username;
    profileRole.textContent = capitalizeFirst(role);
    profileId.textContent = `#${userId}`;
    detailRole.textContent = capitalizeFirst(role);
    
    // Set user avatar initial
    userAvatar.textContent = username.charAt(0).toUpperCase();
    
    // Set member since date (using current date for demo)
    const joinDate = new Date();
    joinDate.setMonth(joinDate.getMonth() - Math.floor(Math.random() * 12));
    memberSince.textContent = joinDate.toLocaleDateString('en-US', { 
        year: 'numeric', 
        month: 'long', 
        day: 'numeric' 
    });
    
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
    
    // Update CSS custom properties for personalized colors
    document.documentElement.style.setProperty('--user-color-1', `hsl(${hue1}, 70%, 60%)`);
    document.documentElement.style.setProperty('--user-color-2', `hsl(${hue2}, 70%, 60%)`);
    
    // Apply personalized gradient
    document.body.style.background = `linear-gradient(135deg, hsl(${hue1}, 70%, 60%) 0%, hsl(${hue2}, 70%, 60%) 100%)`;
}

// Setup navigation
function setupNavigation() {
    navLinks.forEach(link => {
        link.addEventListener('click', (e) => {
            e.preventDefault();
            const sectionName = link.getAttribute('data-section');
            switchSection(sectionName);
            
            // Update active nav link
            navLinks.forEach(l => l.classList.remove('active'));
            link.classList.add('active');
        });
    });
}

// Switch content sections
function switchSection(sectionName) {
    contentSections.forEach(section => {
        section.classList.remove('active');
        if (section.id === `${sectionName}-section`) {
            section.classList.add('active');
        }
    });
    
    // Update URL hash
    window.location.hash = sectionName;
}

// Setup event listeners
function setupEventListeners() {
    // Logout functionality
    logoutUserBtn.addEventListener('click', logout);
    
    // Handle browser back/forward
    window.addEventListener('hashchange', handleHashChange);
    
    // Handle initial hash
    if (window.location.hash) {
        const section = window.location.hash.substring(1);
        const validSections = ['dashboard', 'profile', 'courses', 'grades', 'schedule'];
        if (validSections.includes(section)) {
            switchSection(section);
            // Update active nav
            navLinks.forEach(link => {
                link.classList.remove('active');
                if (link.getAttribute('data-section') === section) {
                    link.classList.add('active');
                }
            });
        }
    }
}

// Handle URL hash changes
function handleHashChange() {
    const section = window.location.hash.substring(1) || 'dashboard';
    switchSection(section);
    
    // Update active nav
    navLinks.forEach(link => {
        link.classList.remove('active');
        if (link.getAttribute('data-section') === section) {
            link.classList.add('active');
        }
    });
}

// Update last login time
function updateLastLogin() {
    const now = new Date();
    lastLogin.textContent = now.toLocaleString('en-US', {
        year: 'numeric',
        month: 'short',
        day: 'numeric',
        hour: '2-digit',
        minute: '2-digit'
    });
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
function capitalizeFirst(str) {
    return str.charAt(0).toUpperCase() + str.slice(1);
}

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