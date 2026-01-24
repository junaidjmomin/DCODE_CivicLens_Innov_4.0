# 🔧 Authentication Fix - Issue Resolution

## Problem Identified

The mobile web app was stuck in an **infinite authentication loop**, causing:
- Hundreds of failed `/api/v1/auth/register` requests (400 Bad Request)
- Hundreds of failed `/api/v1/auth/login` requests (422 Unprocessable Entity)
- Backend server overload and crash

## Root Causes

### 1. Infinite Recursion Bug
**Location**: `mobile-web/src/App.jsx` line 37

**Original Code**:
```javascript
if (!res.ok) {
  await fetch(`${API_BASE}/auth/register`, { ... });
  return this.login(); // ❌ Infinite loop!
}
```

**Issue**: When login failed, it would try to register, then call `login()` again. If registration failed (e.g., user already exists), it would repeat forever.

### 2. Incorrect Login Request Format
**Location**: `mobile-web/src/App.jsx` lines 15-23

**Original Code**:
```javascript
const formData = new URLSearchParams();
formData.append('username', 'surveyor@civiclens.com');
formData.append('password', 'demo123');
// Sent as application/x-www-form-urlencoded
```

**Issue**: Backend expects JSON with `email` field (not `username`), matching the `UserLogin` schema.

### 3. Incorrect Role Enum Value
**Location**: `mobile-web/src/App.jsx` line 34

**Original Code**:
```javascript
role: 'surveyor'  // Sent as uppercase 'SURVEYOR'
```

**Issue**: Backend `UserRole` enum expects lowercase `'surveyor'`.

## Fixes Applied

### 1. Added Retry Guard
```javascript
async login(isRetry = false) {
  // ...
  if (!loginRes.ok) {
    if (!isRetry) {  // ✅ Only retry once
      // Try registration
      return this.login(true);
    } else {
      return false;  // ✅ Stop looping
    }
  }
}
```

### 2. Fixed Login Request Format
```javascript
const loginRes = await fetch(`${API_BASE}/auth/login`, {
  method: 'POST',
  headers: { 'Content-Type': 'application/json' },
  body: JSON.stringify({
    email: 'surveyor@civiclens.com',  // ✅ Correct field name
    password: 'demo123'
  })
});
```

### 3. Fixed Role Enum Value
```javascript
body: JSON.stringify({
  email: 'surveyor@civiclens.com',
  password: 'demo123',
  name: 'Demo Surveyor',
  role: 'surveyor'  // ✅ Lowercase matches backend enum
})
```

### 4. Added Better Error Logging
```javascript
if (regRes.ok) {
  console.log("✅ Registration successful");
} else {
  const errData = await regRes.json().catch(() => ({}));
  console.error("Registration failed:", regRes.status, errData);
  return false;
}
```

## Expected Behavior Now

1. **First Visit**: 
   - Tries to login with `surveyor@civiclens.com`
   - If user doesn't exist, registers the user
   - Retries login once
   - Stores JWT token in localStorage

2. **Subsequent Visits**:
   - Tries to login (user exists)
   - Login succeeds immediately
   - Uses existing token

3. **If Auth Fails**:
   - Logs error to console
   - Returns false gracefully
   - **Does NOT loop infinitely**

## Testing Instructions

1. Open browser console (F12)
2. Navigate to `https://localhost:5173`
3. Look for: `"✅ Authenticated successfully"` or
4. Check network tab for single register + login calls (not hundreds)

## Files Modified

- `mobile-web/src/App.jsx` (lines 12-55)
