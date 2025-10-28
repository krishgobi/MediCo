// Admin Panel JavaScript

// Check if user is authenticated
if (!sessionStorage.getItem('adminAuthenticated')) {
    window.location.href = '/';
}

// DOM Elements
const navTabs = document.querySelectorAll('.nav-tab');
const tabContents = document.querySelectorAll('.tab-content');
const logoutBtn = document.getElementById('logoutBtn');
const addUserForm = document.getElementById('addUserForm');
const formMessage = document.getElementById('formMessage');
const usersGrid = document.getElementById('usersGrid');
const searchUsers = document.getElementById('searchUsers');
const refreshUsers = document.getElementById('refreshUsers');
const deleteModal = document.getElementById('deleteModal');
const deleteUserInfo = document.getElementById('deleteUserInfo');
const confirmDelete = document.getElementById('confirmDelete');
const cancelDelete = document.getElementById('cancelDelete');

let currentDeleteUserId = null;

// Initialize Admin Panel
document.addEventListener('DOMContentLoaded', function() {
    initializeTabs();
    loadUsers();
    setupEventListeners();
});

// Tab Navigation
function initializeTabs() {
    navTabs.forEach(tab => {
        tab.addEventListener('click', () => {
            const tabName = tab.getAttribute('data-tab');
            switchTab(tabName);
        });
    });
}

function switchTab(tabName) {
    // Update nav tabs
    navTabs.forEach(tab => {
        tab.classList.remove('active');
        if (tab.getAttribute('data-tab') === tabName) {
            tab.classList.add('active');
        }
    });

    // Update tab content
    tabContents.forEach(content => {
        content.classList.remove('active');
        if (content.id === `${tabName}-tab`) {
            content.classList.add('active');
        }
    });

    // Load users when switching to users tab
    if (tabName === 'users') {
        loadUsers();
    }
}

// Event Listeners Setup
function setupEventListeners() {
    // Logout functionality
    logoutBtn.addEventListener('click', logout);

    // Add user form submission
    addUserForm.addEventListener('submit', handleAddUser);

    // PIN input validation
    const pinInput = document.getElementById('newPin');
    pinInput.addEventListener('input', function(e) {
        this.value = this.value.replace(/[^0-9]/g, '').slice(0, 4);
    });

    // Search functionality
    searchUsers.addEventListener('input', function() {
        filterUsers(this.value);
    });

    // Refresh users
    refreshUsers.addEventListener('click', loadUsers);

    // Modal event listeners
    cancelDelete.addEventListener('click', () => {
        deleteModal.style.display = 'none';
    });

    confirmDelete.addEventListener('click', deleteUser);

    // Close modal when clicking outside
    window.addEventListener('click', (e) => {
        if (e.target === deleteModal) {
            deleteModal.style.display = 'none';
        }
    });
}

// Logout Function
function logout() {
    sessionStorage.removeItem('adminAuthenticated');
    showMessage('Logging out...', 'success');
    setTimeout(() => {
        window.location.href = '/';
    }, 1000);
}

// Add User Function
async function handleAddUser(e) {
    e.preventDefault();
    
    const formData = new FormData(addUserForm);
    const userData = {
        username: formData.get('username'),
        pin: formData.get('pin'),
        role: formData.get('role'),
        email: formData.get('email') || null
    };

    console.log('Form data extracted:', userData); // Debug log

    // Clean and validate username
    if (userData.username) {
        userData.username = userData.username.trim();
    }

    // Validation
    if (!userData.username || !userData.pin || !userData.role) {
        showFormMessage('Please fill in all required fields.', 'error');
        console.log('Validation failed: missing fields', userData);
        return;
    }

    if (userData.pin.length !== 4 || !/^[0-9]{4}$/.test(userData.pin)) {
        showFormMessage('PIN must be exactly 4 digits.', 'error');
        console.log('PIN validation failed:', userData.pin);
        return;
    }

    if (userData.username.length < 3) {
        showFormMessage('Username must be at least 3 characters long.', 'error');
        console.log('Username too short:', userData.username);
        return;
    }

    // Email validation if provided
    if (userData.email && userData.email.trim()) {
        const emailRegex = /^[^\s@]+@[^\s@]+\.[^\s@]+$/;
        if (!emailRegex.test(userData.email.trim())) {
            showFormMessage('Please enter a valid email address.', 'error');
            return;
        }
        userData.email = userData.email.trim();
    }

    console.log('Sending user data:', userData); // Debug log

    try {
        const response = await fetch('/api/users', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
            },
            body: JSON.stringify(userData)
        });

        const result = await response.json();
        console.log('Server response:', result); // Debug log

        if (response.ok) {
            showFormMessage('User created successfully! 🎉', 'success');
            addUserForm.reset();
            // Switch to users tab and reload
            setTimeout(() => {
                switchTab('users');
                loadUsers();
            }, 1500);
        } else {
            console.error('Server error:', result);
            showFormMessage(result.detail || 'Failed to create user.', 'error');
        }
    } catch (error) {
        console.error('Network error:', error);
        showFormMessage('Network error. Please try again.', 'error');
    }
}

// Load Users Function
async function loadUsers() {
    usersGrid.innerHTML = '<div class="loading">Loading users...</div>';
    
    try {
        const response = await fetch('/api/users');
        const users = await response.json();

        if (response.ok) {
            displayUsers(users);
        } else {
            usersGrid.innerHTML = '<div class="loading">Failed to load users</div>';
        }
    } catch (error) {
        console.error('Error loading users:', error);
        usersGrid.innerHTML = '<div class="loading">Network error loading users</div>';
    }
}

// Display Users Function
function displayUsers(users) {
    if (users.length === 0) {
        usersGrid.innerHTML = `
            <div class="loading">
                <h3>No users found</h3>
                <p>Click "Add User" to create the first user account.</p>
            </div>
        `;
        return;
    }

    const usersHTML = users.map(user => `
        <div class="user-card" data-username="${user.username.toLowerCase()}">
            <div class="user-info">
                <h3>${user.username}</h3>
                <p><strong>Role:</strong> ${capitalizeFirst(user.role)}</p>
                ${user.email ? `<p><strong>Email:</strong> ${user.email}</p>` : '<p><strong>Email:</strong> <em>Not provided</em></p>'}
                <p><strong>Created:</strong> ${formatDate(user.created_at)}</p>
                <p><strong>ID:</strong> #${user.id}</p>
            </div>
            <div class="user-actions">
                <button class="edit-btn" onclick="editUser(${user.id})">
                    ✏️ Edit
                </button>
                <button class="delete-btn" onclick="confirmDeleteUser(${user.id}, '${user.username}')">
                    🗑️ Delete
                </button>
            </div>
        </div>
    `).join('');

    usersGrid.innerHTML = usersHTML;
}

// Filter Users Function
function filterUsers(searchTerm) {
    const userCards = document.querySelectorAll('.user-card');
    const term = searchTerm.toLowerCase();

    userCards.forEach(card => {
        const username = card.getAttribute('data-username');
        const userText = card.textContent.toLowerCase();
        
        if (username.includes(term) || userText.includes(term)) {
            card.style.display = 'block';
            card.style.animation = 'fadeIn 0.3s ease';
        } else {
            card.style.display = 'none';
        }
    });
}

// Delete User Functions
function confirmDeleteUser(userId, username) {
    currentDeleteUserId = userId;
    deleteUserInfo.innerHTML = `
        <strong>Username:</strong> ${username}<br>
        <strong>User ID:</strong> #${userId}
    `;
    deleteModal.style.display = 'block';
}

async function deleteUser() {
    if (!currentDeleteUserId) return;

    try {
        const response = await fetch(`/api/users/${currentDeleteUserId}`, {
            method: 'DELETE'
        });

        const result = await response.json();

        if (response.ok) {
            deleteModal.style.display = 'none';
            showMessage('User deleted successfully! 🗑️', 'success');
            loadUsers();
        } else {
            showMessage(result.detail || 'Failed to delete user.', 'error');
        }
    } catch (error) {
        console.error('Error deleting user:', error);
        showMessage('Network error. Please try again.', 'error');
    }

    currentDeleteUserId = null;
}

// Edit User Function (placeholder)
function editUser(userId) {
    showMessage('Edit functionality coming soon! ✏️', 'success');
}

// Utility Functions
function showFormMessage(message, type) {
    formMessage.textContent = message;
    formMessage.className = `form-message ${type}`;
    formMessage.style.display = 'block';

    if (type === 'success') {
        setTimeout(() => {
            formMessage.style.display = 'none';
        }, 3000);
    }
}

function showMessage(message, type) {
    // Create a temporary message element
    const messageEl = document.createElement('div');
    messageEl.className = `form-message ${type}`;
    messageEl.textContent = message;
    messageEl.style.position = 'fixed';
    messageEl.style.top = '20px';
    messageEl.style.right = '20px';
    messageEl.style.zIndex = '3000';
    messageEl.style.animation = 'slideInRight 0.3s ease';
    
    document.body.appendChild(messageEl);
    
    setTimeout(() => {
        messageEl.style.animation = 'slideOutRight 0.3s ease';
        setTimeout(() => {
            document.body.removeChild(messageEl);
        }, 300);
    }, 3000);
}

function capitalizeFirst(str) {
    return str.charAt(0).toUpperCase() + str.slice(1);
}

function formatDate(dateString) {
    const date = new Date(dateString);
    return date.toLocaleDateString() + ' ' + date.toLocaleTimeString([], {hour: '2-digit', minute:'2-digit'});
}

// Add custom animations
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