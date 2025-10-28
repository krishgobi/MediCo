// Main hello button functionality
document.getElementById("helloBtn").addEventListener("click", async () => {
  const res = await fetch("/api/hello");
  const data = await res.json();
  document.getElementById("response").innerText = data.message;
});

// User PIN login functionality
const userLoginForm = document.getElementById("userLoginForm");
const userLoginMessage = document.getElementById("userLoginMessage");
const userPinInput = document.getElementById("userPin");

// Setup user login
userLoginForm.addEventListener("submit", async (e) => {
  e.preventDefault();
  
  const pin = userPinInput.value.trim();
  
  if (pin.length !== 4 || !/^[0-9]{4}$/.test(pin)) {
    showUserMessage("Please enter a valid 4-digit PIN", "error");
    return;
  }
  
  try {
    showUserMessage("Authenticating...", "success");
    
    const response = await fetch('/api/users/authenticate-pin', {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
      },
      body: JSON.stringify({ pin: pin })
    });
    
    const result = await response.json();
    
    if (response.ok && result.success) {
      showUserMessage(`Welcome back, ${result.user.username}! 🎉`, "success");
      
      // Store user data in session
      sessionStorage.setItem('userData', JSON.stringify(result.user));
      
      // Redirect to personalized welcome page
      setTimeout(() => {
        window.location.href = '/welcome';
      }, 1500);
    } else {
      showUserMessage(result.message || "Invalid PIN. Please try again.", "error");
      userPinInput.value = "";
      userPinInput.focus();
    }
  } catch (error) {
    console.error('Login error:', error);
    showUserMessage("Network error. Please try again.", "error");
  }
});

// PIN input validation and formatting
userPinInput.addEventListener('input', function(e) {
  // Only allow digits
  this.value = this.value.replace(/[^0-9]/g, '').slice(0, 4);
});

// Auto-focus PIN input when page loads
document.addEventListener('DOMContentLoaded', function() {
  // Don't auto-focus anymore since login is hidden initially
  console.log('Page loaded - login section hidden');
});

// Function to show user login messages
function showUserMessage(message, type) {
  userLoginMessage.textContent = message;
  userLoginMessage.className = `login-message ${type}`;
  userLoginMessage.style.display = 'block';

  if (type === 'success') {
    setTimeout(() => {
      userLoginMessage.style.display = 'none';
    }, 4000);
  }
}

// Function to highlight login section when clicking Login nav
function showLoginSection() {
  const loginSection = document.getElementById('loginSection');
  
  // Show the login section with smooth animation
  loginSection.style.display = 'block';
  loginSection.style.opacity = '0';
  loginSection.style.transform = 'translateY(-20px)';
  
  // Animate in
  setTimeout(() => {
    loginSection.style.transition = 'all 0.4s ease';
    loginSection.style.opacity = '1';
    loginSection.style.transform = 'translateY(0)';
  }, 10);
  
  // Scroll to and focus
  setTimeout(() => {
    loginSection.scrollIntoView({ behavior: 'smooth' });
    userPinInput.focus();
    
    // Add a highlight effect
    loginSection.style.boxShadow = '0 0 0 4px rgba(102, 126, 234, 0.3)';
    setTimeout(() => {
      loginSection.style.boxShadow = '';
    }, 2000);
  }, 200);
}

// Admin functionality
const adminBtn = document.getElementById("adminBtn");
const adminModal = document.getElementById("adminModal");
const closeModal = document.querySelector(".close");
const adminForm = document.getElementById("adminForm");
const loginMessage = document.getElementById("loginMessage");

// Admin credentials
const ADMIN_USERNAME = "Gobi";
const ADMIN_PASSWORD = "Gobi@14";

// Open admin modal
adminBtn.addEventListener("click", () => {
  adminModal.style.display = "block";
  document.getElementById("adminUsername").focus();
});

// Close modal when clicking X
closeModal.addEventListener("click", () => {
  adminModal.style.display = "none";
  clearForm();
});

// Close modal when clicking outside
window.addEventListener("click", (event) => {
  if (event.target === adminModal) {
    adminModal.style.display = "none";
    clearForm();
  }
});

// Handle admin login form submission
adminForm.addEventListener("submit", (e) => {
  e.preventDefault();
  
  const username = document.getElementById("adminUsername").value;
  const password = document.getElementById("adminPassword").value;
  
  if (username === ADMIN_USERNAME && password === ADMIN_PASSWORD) {
    showMessage("Login successful! Welcome, Admin.", "success");
    setTimeout(() => {
      adminModal.style.display = "none";
      clearForm();
      // Here you can redirect to admin panel or show admin features
      showAdminPanel();
    }, 1500);
  } else {
    showMessage("Invalid username or password. Please try again.", "error");
    // Clear password field
    document.getElementById("adminPassword").value = "";
  }
});

// Show message in modal
function showMessage(text, type) {
  loginMessage.textContent = text;
  loginMessage.className = `message ${type}`;
  loginMessage.style.display = "block";
}

// Clear form and message
function clearForm() {
  adminForm.reset();
  loginMessage.style.display = "none";
  loginMessage.className = "message";
}

// Show admin panel (placeholder function)
function showAdminPanel() {
  showMessage("Login successful! Redirecting to Admin Panel...", "success");
  
  // Set authentication flag
  sessionStorage.setItem('adminAuthenticated', 'true');
  
  // Change admin button to show logged in status
  adminBtn.innerHTML = "🔓 Admin Panel";
  adminBtn.style.background = "linear-gradient(135deg, #4caf50, #45a049)";
  
  // Redirect to admin panel after short delay
  setTimeout(() => {
    window.location.href = '/admin';
  }, 1500);
}

// Add keyboard shortcuts
document.addEventListener("keydown", (e) => {
  // ESC to close modal
  if (e.key === "Escape" && adminModal.style.display === "block") {
    adminModal.style.display = "none";
    clearForm();
  }
  
  // Ctrl+Alt+A to open admin panel quickly
  if (e.ctrlKey && e.altKey && e.key === "a") {
    e.preventDefault();
    adminBtn.click();
  }
});
