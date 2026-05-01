# UI/UX & Premium Design

CloudSecure AI features a **Premium Design System** built with modern web technologies, focusing on clarity, responsiveness, and aesthetic appeal.

## 🎨 Design Principles
- **Glassmorphism**: Subtle backgrounds and translucent panels for a modern "premium" feel.
- **Micro-Animations**: Smooth transitions on hover and page changes.
- **Accessibility**: High-contrast text and clear visual status indicators (Green/Red/Amber).
- **Responsive Layout**: Fluid grid system that adapts to mobile, tablet, and desktop.

## 🌗 Theme Management
The dashboard supports a global **Dark Mode** toggle.
- **Persistence**: User preference is saved in `localStorage`.
- **Implementation**: Managed via CSS Variables (`--bg-page`, `--text-primary`, etc.) in `style.css`.
- **Sync**: Automatically applied on page load by `auth.js`.

## 📊 Data Visualization
Interactive charts are powered by **Chart.js**:
1. **Doughnut Chart**: Shows the distribution of Normal vs Suspicious logs.
2. **Line Chart**: Tracks activity trends and anomaly spikes over time.
3. **Status Badges**: Real-time connection status indicator for the AI Engine and Blockchain Network.

## 📱 Page Walkthrough

### 1. Security Dashboard
The central hub showing high-level stats, latest activity, and trends.
![Dashboard UI](C:/Users/Acer/.gemini/antigravity/brain/2a60e1b5-8f95-4aca-8b81-b0a2b13df4db/.system_generated/click_feedback/click_feedback_1777547659108.png)

### 2. Detection Results
A powerful table view with filtering and search capabilities. Suspicious rows are highlighted in red.
![Detection Results](C:/Users/Acer/.gemini/antigravity/brain/2a60e1b5-8f95-4aca-8b81-b0a2b13df4db/.system_generated/click_feedback/click_feedback_1777547680059.png)

### 3. Blockchain Audit Trail
Immutable proof of all detected anomalies, including transaction hashes and block indices.
![Blockchain Audit](C:/Users/Acer/.gemini/antigravity/brain/2a60e1b5-8f95-4aca-8b81-b0a2b13df4db/.system_generated/click_feedback/click_feedback_1777547698304.png)

### 4. Settings & Configuration
User profile management and UI preferences.
![Settings](C:/Users/Acer/.gemini/antigravity/brain/2a60e1b5-8f95-4aca-8b81-b0a2b13df4db/.system_generated/click_feedback/click_feedback_1777547724089.png)
