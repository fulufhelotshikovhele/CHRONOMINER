import tkinter as tk
from tkinter import messagebox, ttk, simpledialog, filedialog
import pandas as pd
import matplotlib.pyplot as plt
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
import folium
import webbrowser
import os
import shutil
from datetime import datetime
import threading


# Loading CSV Data with Enhanced Error Handling
DATA_DIR = r"C:\Minn2020_project\app\data"
os.makedirs(DATA_DIR, exist_ok=True)  # Ensure data directory exists

try:
    users_df = pd.read_csv(os.path.join(DATA_DIR, "users.csv"))
    roles_df = pd.read_csv(os.path.join(DATA_DIR, "roles.csv"))
    minerals_df = pd.read_csv(os.path.join(DATA_DIR, "minerals.csv"))
    countries_df = pd.read_csv(os.path.join(DATA_DIR, "countries.csv"))
    sites_df = pd.read_csv(os.path.join(DATA_DIR, "sites.csv"))
    production_df = pd.read_csv(os.path.join(DATA_DIR, "production_stats.csv"))

    # Convert all ID columns to string
    users_df['RoleID'] = users_df['RoleID'].astype(str)
    roles_df['RoleID'] = roles_df['RoleID'].astype(str)
    minerals_df['MineralID'] = minerals_df['MineralID'].astype(str)
    countries_df['CountryID'] = countries_df['CountryID'].astype(str)
    sites_df['CountryID'] = sites_df['CountryID'].astype(str)
    sites_df['MineralID'] = sites_df['MineralID'].astype(str)
    production_df['MineralID'] = production_df['MineralID'].astype(str)
    production_df['CountryID'] = production_df['CountryID'].astype(str)

except FileNotFoundError as e:
    temp_root = tk.Tk()
    temp_root.withdraw()
    messagebox.showerror(
        "File Error",
        f"Missing CSV file:\n{e.filename}\n\nEnsure all files are in:\n{DATA_DIR}"
    )
    temp_root.destroy()
    exit()


# Global Variables
current_user = None
current_role = None
current_role_id = None

# Different color themes in-use
COLORS = {
    'primary': '#4361ee',
    'primary_dark': '#3a56d4',
    'secondary': '#4cc9f0',
    'success': '#2ec4b6',
    'warning': '#ff9e00',
    'danger': '#e63946',
    'dark': '#1d3557',
    'light_bg': '#f8f9fa',
    'card_bg': '#ffffff',
    'border': '#e9ecef',
    'text_primary': '#212529',
    'text_secondary': '#6c757d',
    'hover_bg': '#f1f6ff'
}

# Helper Functions

def get_role_info(role_id):
    role_row = roles_df[roles_df['RoleID'] == role_id]
    if not role_row.empty:
        row = role_row.iloc[0]
        return row['RoleName'], row.get('Permissions', '')
    return "Unknown", ""

def authenticate_user(username, password):
    user_row = users_df[(users_df['Username'] == username) & (users_df['PasswordHash'] == password)]
    if not user_row.empty:
        user = user_row.iloc[0]
        role_name, _ = get_role_info(user['RoleID'])
        return user['Username'], role_name, user['RoleID']
    return None, None, None

def format_large_number(num):
    try:
        return f"{int(num):,}"
    except:
        return str(num)

def backup_csv(filepath):
    """Create timestamped backup before editing."""
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    backup_path = filepath.replace(".csv", f"_backup_{timestamp}.csv")
    shutil.copy2(filepath, backup_path)

def animate_count(label, start, end, duration=1.0):
    """Smooth counter animation for stats."""
    if start == end:
        label.config(text=format_large_number(end))
        return
    steps = 30
    step_value = (end - start) / steps
    delay = int(duration * 1000 / steps)

    def update(i):
        if i <= steps:
            val = int(start + step_value * i)
            label.config(text=format_large_number(val))
            label.after(delay, update, i + 1)
        else:
            label.config(text=format_large_number(end))
    update(0)

# load last login time
def save_last_login():
    """Save current timestamp as last login."""
    timestamp = datetime.now().strftime('%Y-%m-%d %H:%M')
    with open(os.path.join(DATA_DIR, "last_login.txt"), "w") as f:
        f.write(timestamp)

def load_last_login():
    """Load last login timestamp, or return 'Never' if not found."""
    try:
        with open(os.path.join(DATA_DIR, "last_login.txt"), "r") as f:
            return f.read().strip()
    except FileNotFoundError:
        return "Never"

# Main Application Class

class MineralsApp:
    def __init__(self, root):
        self.root = root
        self.root.title("ChronoMiner")
        self.root.geometry("1100x800")
        self.root.configure(bg=COLORS['light_bg'])
        self.center_window()
        self.setup_styles()
        self.create_login_screen()

    def center_window(self):
        self.root.update_idletasks()
        width = 1100
        height = 800
        x = (self.root.winfo_screenwidth() // 2) - (width // 2)
        y = (self.root.winfo_screenheight() // 2) - (height // 2)
        self.root.geometry(f'{width}x{height}+{x}+{y}')

    def setup_styles(self):
        style = ttk.Style()
        style.theme_use("clam")
        style.configure("TButton", font=("Segoe UI", 10, "bold"), padding=8, borderwidth=0)
        style.configure("TLabel", background=COLORS['light_bg'], font=("Segoe UI", 10))
        style.configure("Header.TLabel", font=("Segoe UI", 24, "bold"), background=COLORS['light_bg'], foreground=COLORS['primary'])
        style.configure("SubHeader.TLabel", font=("Segoe UI", 12), background=COLORS['light_bg'], foreground=COLORS['text_secondary'])
        style.configure("Treeview", background=COLORS['card_bg'], foreground=COLORS['text_primary'], fieldbackground=COLORS['card_bg'], rowheight=28)
        style.configure("Treeview.Heading", font=("Segoe UI", 10, "bold"), background=COLORS['primary'], foreground=COLORS['card_bg'])
        style.map("Treeview.Heading", background=[('active', COLORS['primary_dark'])])

    def create_login_screen(self):
        self.clear_window()
        main_frame = tk.Frame(self.root, bg=COLORS['light_bg'])
        main_frame.pack(fill=tk.BOTH, expand=True)

        # Animated title
        title_frame = tk.Frame(main_frame, bg=COLORS['light_bg'])
        title_frame.pack(pady=(80, 40))
        title_label = tk.Label(title_frame, text="💎 ChronoMiner", font=("Segoe UI", 28, "bold"), bg=COLORS['light_bg'], fg=COLORS['dark'])
        title_label.pack()
        subtitle = tk.Label(title_frame, text="Group 31 Secure Intelligence Platform", font=("Segoe UI", 14), bg=COLORS['light_bg'], fg=COLORS['text_secondary'])
        subtitle.pack()

        # Login card 
        card = tk.Frame(main_frame, bg=COLORS['card_bg'], width=400, height=460, relief="flat", highlightbackground=COLORS['border'], highlightthickness=1)
        card.pack(pady=20)
        card.pack_propagate(False)

        tk.Label(card, text="🔐 Secure Login", font=("Segoe UI", 16, "bold"), bg=COLORS['card_bg'], fg=COLORS['primary']).pack(pady=(25, 20))

        tk.Label(card, text="👤 Username", bg=COLORS['card_bg'], fg=COLORS['text_secondary'], font=("Segoe UI", 10), anchor="w").pack(fill=tk.X, padx=40, pady=(10, 5))
        self.username_entry = tk.Entry(card, font=("Segoe UI", 12), relief="flat", bg=COLORS['hover_bg'], highlightthickness=2, highlightbackground=COLORS['border'], highlightcolor=COLORS['primary'])
        self.username_entry.pack(fill=tk.X, padx=40, ipady=8)

        tk.Label(card, text="🔒 Password", bg=COLORS['card_bg'], fg=COLORS['text_secondary'], font=("Segoe UI", 10), anchor="w").pack(fill=tk.X, padx=40, pady=(15, 5))
        self.password_entry = tk.Entry(card, show="•", font=("Segoe UI", 12), relief="flat", bg=COLORS['hover_bg'], highlightthickness=2, highlightbackground=COLORS['border'], highlightcolor=COLORS['primary'])
        self.password_entry.pack(fill=tk.X, padx=40, ipady=8)
        self.password_entry.bind('<Return>', lambda e: self.handle_login())

        login_btn = tk.Button(card, text="🚀 Login", command=self.handle_login, bg=COLORS['primary'], fg=COLORS['card_bg'], font=("Segoe UI", 12, "bold"), relief="flat", cursor="hand2", bd=0, activebackground=COLORS['primary_dark'])
        login_btn.pack(fill=tk.X, padx=40, pady=(30, 20), ipady=8)

        info_frame = tk.Frame(card, bg=COLORS['light_bg'])
        info_frame.pack(fill=tk.X, padx=40, pady=(20, 0))
        tk.Label(info_frame, text="ℹ️ Demo Credentials", font=("Segoe UI", 10, "bold"), bg=COLORS['light_bg'], fg=COLORS['dark']).pack(anchor="w")
        credentials = "Admin: admin01 / hash***\nInvestor: investor01 / hash***\nResearcher: research01 / hash***"
        tk.Label(info_frame, text=credentials, font=("Segoe UI", 9), bg=COLORS['light_bg'], fg=COLORS['text_secondary'], justify=tk.LEFT).pack(anchor="w")

        footer = tk.Label(self.root, text="University of the Witwatersrand • School of Mining Engineering • Group 31", font=("Segoe UI", 9), bg=COLORS['light_bg'], fg=COLORS['text_secondary'])
        footer.pack(side=tk.BOTTOM, pady=15)

    def handle_login(self):
        username = self.username_entry.get().strip()
        password = self.password_entry.get()
        if not username or not password:
            messagebox.showwarning("Input Required", "Please enter both username and password.")
            return

        global current_user, current_role, current_role_id
        current_user, current_role, current_role_id = authenticate_user(username, password)

        if current_user:
            messagebox.showinfo("Login Successful", f"Welcome, {current_user}!\nRole: {current_role}")
            save_last_login()  # Save actual login time
            self.create_dashboard()
        else:
            messagebox.showerror("Login Failed", "Invalid username or password.")
            self.password_entry.delete(0, tk.END)

    def clear_window(self):
        for widget in self.root.winfo_children():
            widget.destroy()

    def create_dashboard(self):
        self.clear_window()

        # Header
        header = tk.Frame(self.root, bg=COLORS['primary'], height=110)
        header.pack(fill="x")
        header.pack_propagate(False)
        header_content = tk.Frame(header, bg=COLORS['primary'])
        header_content.pack(fill="both", expand=True, padx=45)
        tk.Label(header_content, text="🌍 Dashboard", font=("Segoe UI", 22, "bold"), bg=COLORS['primary'], fg=COLORS['card_bg']).pack(side=tk.LEFT, pady=20)
        
        # User info and Last login in header
        user_frame = tk.Frame(header_content, bg=COLORS['primary'])
        user_frame.pack(side=tk.RIGHT, pady=15)
        tk.Label(user_frame, text=f"👤 {current_user}", font=("Segoe UI", 12, "bold"), bg=COLORS['primary'], fg=COLORS['card_bg']).pack(anchor="e")
        tk.Label(user_frame, text=f"Role: {current_role}", font=("Segoe UI", 10), bg=COLORS['primary'], fg='#cce5ff').pack(anchor="e")
        
        last_login = load_last_login()
        tk.Label(user_frame, text=f"🕒 Last login: {last_login}", font=("Segoe UI", 9), bg=COLORS['primary'], fg='#cce5ff').pack(anchor="e", pady=(5, 0))

        # Stats with animation
        stats_frame = tk.Frame(self.root, bg=COLORS['light_bg'])
        stats_frame.pack(fill="x", padx=40, pady=(25, 20))
        stats = [
            ("💎", len(minerals_df), "Minerals", COLORS['primary']),
            ("🌍", len(countries_df), "Countries", COLORS['success']),
            ("📍", len(sites_df), "Sites", COLORS['secondary']),
            ("📊", len(production_df), "Records", COLORS['warning'])
        ]
        for i, (icon, value, label, color) in enumerate(stats):
            card = tk.Frame(stats_frame, bg=COLORS['card_bg'], relief="flat", highlightbackground=COLORS['border'], highlightthickness=1)
            card.grid(row=0, column=i, padx=10, sticky="ew", ipady=20)
            stats_frame.grid_columnconfigure(i, weight=1)
            tk.Label(card, text=icon, font=("Segoe UI", 32), bg=COLORS['card_bg']).pack(pady=(10, 0))
            count_label = tk.Label(card, text="0", font=("Segoe UI", 24, "bold"), bg=COLORS['card_bg'], fg=color)
            count_label.pack()
            tk.Label(card, text=label, font=("Segoe UI", 11), bg=COLORS['card_bg'], fg=COLORS['text_secondary']).pack(pady=(0, 10))
            # Animate count
            self.root.after(300 + i*150, lambda l=count_label, v=value: animate_count(l, 0, v))

        # Quick Actions
        actions_frame = tk.Frame(self.root, bg=COLORS['light_bg'])
        actions_frame.pack(fill="both", expand=True, padx=40, pady=(0, 20))
        tk.Label(actions_frame, text="⚡ Quick Actions", font=("Segoe UI", 18, "bold"), bg=COLORS['light_bg'], fg=COLORS['dark']).pack(anchor="w", pady=(10, 20))

        buttons_data = []
        buttons_data.append(("📊", "Minerals Database", "View & manage mineral catalog", self.show_minerals, COLORS['primary']))
        buttons_data.append(("🌍", "Country Profiles", "Explore GDP, revenue & projects", self.show_countries, COLORS['success']))
        buttons_data.append(("📈", "Production Trends", "Analyze historical output", self.show_production, COLORS['warning']))
        buttons_data.append(("🗺️", "Interactive Map", "Satellite view of all sites", self.show_map, COLORS['secondary']))

        if current_role_id in ['1', '2']:
            buttons_data.append(("📍", "Mineral Sites", "View & manage site locations", self.show_sites, COLORS['primary']))

        if current_role_id == '1':
            buttons_data.append(("👥", "User Management", "Add, edit, or remove users", self.show_users, COLORS['danger']))

        # ONLY Investor can export data 
        if current_role_id == '2':
            buttons_data.append(("📤", "Export Data", "Download CSV/Excel reports", self.export_data, COLORS['success']))

        # Add Insight for Researcher
        if current_role_id == '3':
            buttons_data.append(("📝", "Add Insight", "Contribute research notes", self.add_insight, COLORS['warning']))

        button_frame = tk.Frame(actions_frame, bg=COLORS['light_bg'])
        button_frame.pack(fill="both", expand=True)
        for i, (icon, title, desc, cmd, color) in enumerate(buttons_data):
            row = i // 3
            col = i % 3
            self.create_action_button(button_frame, icon, title, desc, cmd, color, row, col)
        for col in range(3):
            button_frame.grid_columnconfigure(col, weight=1)

        # Footer  logout button 
        footer = tk.Frame(self.root, bg=COLORS['light_bg'])
        footer.pack(side=tk.BOTTOM, fill="x", padx=40, pady=(0, 15))
        logout_btn = tk.Button(footer, text="🚪 Logout", command=self.create_login_screen, bg=COLORS['danger'], fg=COLORS['card_bg'], font=("Segoe UI", 11, "bold"), relief="flat", cursor="hand2", bd=0)
        logout_btn.pack(fill="x", ipady=10)

    def create_action_button(self, parent, icon, title, description, command, color, row, col):
        btn = tk.Frame(parent, bg=COLORS['card_bg'], relief="flat", highlightbackground=COLORS['border'], highlightthickness=1, cursor="hand2")
        btn.grid(row=row, column=col, padx=10, pady=10, sticky="nsew")
        btn.bind("<Button-1>", lambda e: command())
        btn.bind("<Enter>", lambda e: btn.config(bg=COLORS['hover_bg']))
        btn.bind("<Leave>", lambda e: btn.config(bg=COLORS['card_bg']))

        icon_label = tk.Label(btn, text=icon, font=("Segoe UI", 32), bg=COLORS['card_bg'], fg=color)
        icon_label.pack(pady=(15, 5))
        icon_label.bind("<Button-1>", lambda e: command())

        title_label = tk.Label(btn, text=title, font=("Segoe UI", 12, "bold"), bg=COLORS['card_bg'], fg=COLORS['dark'])
        title_label.pack()
        title_label.bind("<Button-1>", lambda e: command())

        desc_label = tk.Label(btn, text=description, font=("Segoe UI", 9), bg=COLORS['card_bg'], fg=COLORS['text_secondary'], wraplength=180)
        desc_label.pack(pady=(0, 15))
        desc_label.bind("<Button-1>", lambda e: command())

        parent.grid_rowconfigure(row, weight=1)

    #  Export & Insight Features 

    def export_data(self):
        if current_role_id != '2': 
            messagebox.showwarning("Access Denied", "Export is only available to Investors.")
            return

        file_path = filedialog.asksaveasfilename(
            defaultextension=".xlsx",
            filetypes=[("Excel files", "*.xlsx"), ("CSV files", "*.csv")],
            title="Export Data"
        )
        if not file_path:
            return

        try:
            with pd.ExcelWriter(file_path, engine='openpyxl') as writer:
                minerals_df.to_excel(writer, sheet_name="Minerals", index=False)
                countries_df.to_excel(writer, sheet_name="Countries", index=False)
                sites_df.to_excel(writer, sheet_name="Sites", index=False)
                production_df.to_excel(writer, sheet_name="Production", index=False)
            messagebox.showinfo("Export Success", f"Data exported to:\n{file_path}")
        except Exception as e:
            messagebox.showerror("Export Error", str(e))

    def add_insight(self):
        if current_role_id != '3':
            messagebox.showwarning("Access Denied", "Only Researchers can add insights.")
            return

        insight = simpledialog.askstring("Add Insight", "Enter your research insight:")
        if insight:
            insights_file = os.path.join(DATA_DIR, "research_insights.txt")
            with open(insights_file, "a", encoding="utf-8") as f:
                f.write(f"[{datetime.now().strftime('%Y-%m-%d %H:%M')}] {current_user}: {insight}\n")
            messagebox.showinfo("Success", "Insight saved to research_insights.txt")

    #  Existing Data Views 

    def show_minerals(self):
        cols = ['MineralName', 'Description', 'MarketPriceUSD_per_tonne']
        df = minerals_df[cols].copy()
        df_display = df.copy()
        df_display['MarketPriceUSD_per_tonne'] = df_display['MarketPriceUSD_per_tonne'].apply(lambda x: f"${format_large_number(x)}")
        df_display = df_display.rename(columns={'MarketPriceUSD_per_tonne': 'Price (USD/tonne)'})
        self.show_table_window("💎 Minerals Database", df_display, source_name='minerals', editable=(current_role_id == '1'))

    def show_countries(self):
        cols = ['CountryName', 'GDP_BillionUSD', 'MiningRevenue_BillionUSD', 'KeyProjects']
        df = countries_df[cols].copy()
        df_display = df.copy()
        df_display['GDP_BillionUSD'] = df_display['GDP_BillionUSD'].apply(lambda x: f"${x}B")
        df_display['MiningRevenue_BillionUSD'] = df_display['MiningRevenue_BillionUSD'].apply(lambda x: f"${x}B")
        df_display = df_display.rename(columns={'GDP_BillionUSD': 'GDP', 'MiningRevenue_BillionUSD': 'Mining Revenue'})
        self.show_table_window("🌍 Country Profiles", df_display, source_name='countries', editable=(current_role_id == '1'))

    def show_sites(self):
        site_info = sites_df[['SiteName', 'CountryID', 'MineralID', 'Latitude', 'Longitude']].copy()
        site_info = site_info.merge(countries_df[['CountryID', 'CountryName']], on='CountryID', how='left')
        site_info = site_info.merge(minerals_df[['MineralID', 'MineralName']], on='MineralID', how='left')
        site_info_display = site_info[['SiteName', 'CountryName', 'MineralName', 'Latitude', 'Longitude']]
        self.show_table_window("📍 Mineral Sites", site_info_display, source_name='sites', editable=(current_role_id == '1'))

    def show_users(self):
        if current_role_id != '1':
            messagebox.showwarning("Access Denied", "Only Administrators can manage users.")
            return
        user_info = users_df[['Username', 'RoleID', 'Email']].copy()
        user_info = user_info.merge(roles_df[['RoleID', 'RoleName']], on='RoleID', how='left')
        user_info = user_info[['Username', 'RoleName', 'Email']]
        self.show_table_window("👥 User Management", user_info, source_name='users', editable=True)

    def show_production(self):
        if production_df.empty:
            messagebox.showinfo("No Data", "No production data available.")
            return

        top = tk.Toplevel(self.root)
        top.title("📈 Production Trends (Bar Chart)")
        top.geometry("1000x650")
        top.configure(bg=COLORS['card_bg'])

        df = production_df.copy()
        df = df.merge(countries_df[['CountryID', 'CountryName']], on='CountryID', how='left')
        df = df.merge(minerals_df[['MineralID', 'MineralName']], on='MineralID', how='left')

        try:
            fig, ax = plt.subplots(figsize=(10, 5.5))

            # Always group by Year and CountryName 
            pivot = df.groupby(['Year', 'CountryName'])['Production_tonnes'].sum().unstack(fill_value=0)
            pivot.plot(kind='bar', ax=ax, width=0.8)
            ax.set_title("Annual Production by Country (Tonnes)", fontsize=16, fontweight='bold', pad=15)
            ax.legend(title="Country", bbox_to_anchor=(1.02, 1), loc='upper left')

            ax.set_xlabel("Year", fontsize=12)
            ax.set_ylabel("Production (Tonnes)", fontsize=12)
            ax.grid(True, linestyle='--', alpha=0.5, axis='y')
            plt.xticks(rotation=0)
            plt.tight_layout()

            canvas = FigureCanvasTkAgg(fig, master=top)
            canvas.draw()
            canvas.get_tk_widget().pack(fill=tk.BOTH, expand=True, padx=20, pady=20)
            tk.Button(top, text="Close", command=top.destroy, bg=COLORS['danger'], fg='white', font=("Segoe UI", 10, "bold")).pack(pady=10)

        except Exception as e:
            messagebox.showerror("Chart Error", f"Could not generate bar chart:\n{str(e)}")
            top.destroy()

    # MODERN MAP with 3 base layers and better visuals
    def show_map(self):
        def _load_map():
            try:
                m = folium.Map(
                    location=[-8.0, 25.0],
                    zoom_start=3,
                    tiles=None,
                    control_scale=True  # Adds scale bar
                )

                # 🛰️ Satellite (Esri)
                folium.TileLayer(
                    tiles='https://server.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/tile/{z}/{y}/{x}',
                    attr='Esri',
                    name='🛰️ Satellite (High-Res)',
                    overlay=False
                ).add_to(m)

                # ⛰️ Topographic (shows buildings, roads, terrain)
                folium.TileLayer(
                    tiles='https://{s}.tile.opentopomap.org/{z}/{x}/{y}.png',
                    attr='OpenTopoMap',
                    name='⛰️ Topographic',
                    overlay=False
                ).add_to(m)

                # 🏙️ Light (modern, clean urban view)
                folium.TileLayer(
                    tiles='https://cartodb-basemaps-{s}.global.ssl.fastly.net/light_all/{z}/{x}/{y}.png',
                    attr='CartoDB',
                    name='🏙️ Light (Modern)',
                    overlay=False
                ).add_to(m)

                # MERGE mineral and country names into sites for map display
                map_sites = sites_df.copy()
                map_sites = map_sites.merge(countries_df[['CountryID', 'CountryName']], on='CountryID', how='left')
                map_sites = map_sites.merge(minerals_df[['MineralID', 'MineralName']], on='MineralID', how='left')

                for _, row in map_sites.iterrows():
                    popup_html = f"""
                    <div style="font-family: Segoe UI; min-width:220px; line-height:1.4">
                        <b>⛏️ {row['SiteName']}</b><br>
                        <b>Mineral:</b> {row.get('MineralName', 'Unknown')}<br>
                        <b>Country:</b> {row.get('CountryName', 'Unknown')}<br>
                        <b>Location:</b> {row['Latitude']:.4f}, {row['Longitude']:.4f}
                    </div>
                    """
                    folium.Marker(
                        location=[row['Latitude'], row['Longitude']],
                        popup=folium.Popup(popup_html, max_width=300),
                        tooltip=f"{row['SiteName']} ({row.get('MineralName', 'N/A')})",
                        icon=folium.Icon(color='red', icon='industry', prefix='fa')  
                    ).add_to(m)

                folium.LayerControl().add_to(m)
                map_path = os.path.join(os.getcwd(), "mineral_sites_map.html")
                m.save(map_path)
                self.root.after(0, lambda: webbrowser.open('file://' + map_path))
            except Exception as e:
                self.root.after(0, lambda: messagebox.showerror("Map Error", f"Failed to generate map:\n{str(e)}"))
            finally:
                self.root.after(0, loading_label.destroy)

        # Show loading
        loading = tk.Toplevel(self.root)
        loading.title("Loading Map")
        loading.geometry("300x100")
        loading.resizable(False, False)
        loading_label = tk.Label(loading, text="🌍 Generating interactive map...\nPlease wait", font=("Segoe UI", 11))
        loading_label.pack(expand=True)
        threading.Thread(target=_load_map, daemon=True).start()

    def show_table_window(self, title, df, source_name=None, editable=False):
        top = tk.Toplevel(self.root)
        top.title(title)
        top.geometry("1000x650")
        top.configure(bg=COLORS['card_bg'])

        header = tk.Frame(top, bg=COLORS['primary'], height=70)
        header.pack(fill="x")
        tk.Label(header, text=title, font=("Segoe UI", 18, "bold"), bg=COLORS['primary'], fg=COLORS['card_bg']).pack(pady=18)

        button_frame = tk.Frame(top, bg=COLORS['card_bg'])
        button_frame.pack(fill='x', padx=20, pady=10)

        if editable:
            tk.Button(button_frame, text="✏️ Edit Selected", command=lambda: self.edit_record(top, df, source_name), bg=COLORS['warning'], fg='white').pack(side=tk.LEFT, padx=5)
            tk.Button(button_frame, text="🗑️ Delete Selected", command=lambda: self.delete_record(top, df, source_name), bg=COLORS['danger'], fg='white').pack(side=tk.LEFT, padx=5)

        if current_role_id =='2':
            tk.Button(button_frame, text="📤 Export to CSV", command=lambda: self.export_table(df), bg=COLORS['success'], fg='white').pack(side=tk.RIGHT, padx=5)

        # Treeview
        tree_frame = tk.Frame(top)
        tree_frame.pack(fill=tk.BOTH, expand=True, padx=20, pady=(0, 20))
        tree = ttk.Treeview(tree_frame, columns=list(df.columns), show="headings")
        for col in df.columns:
            tree.heading(col, text=col)
            tree.column(col, width=130, anchor='w')
        for idx, row in df.iterrows():
            tree.insert("", "end", iid=idx, values=list(row), tags=('evenrow' if idx % 2 == 0 else 'oddrow'))
        tree.tag_configure('evenrow', background=COLORS['card_bg'])
        tree.tag_configure('oddrow', background="#fafafa")
        tree.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        v_scroll = ttk.Scrollbar(tree_frame, orient="vertical", command=tree.yview)
        v_scroll.pack(side=tk.RIGHT, fill=tk.Y)
        tree.configure(yscrollcommand=v_scroll.set)

        top.tree = tree
        top.df = df
        top.source = source_name

    def export_table(self, df):
        file = filedialog.asksaveasfilename(defaultextension=".csv", filetypes=[("CSV files", "*.csv")])
        if file:
            df.to_csv(file, index=False)
            messagebox.showinfo("Exported", f"Table saved to:\n{file}")

    # Edit/Delete Logic 

    def edit_record(self, window, df_display, source):
        tree = window.tree
        selected = tree.selection()
        if not selected:
            messagebox.showwarning("No Selection", "Please select a row to edit.")
            return
        idx = int(selected[0])

        config = {
            'minerals': {'cols': ['MineralName', 'Description', 'MarketPriceUSD_per_tonne'], 'file': os.path.join(DATA_DIR, "minerals.csv"), 'df': minerals_df},
            'countries': {'cols': ['CountryName', 'GDP_BillionUSD', 'MiningRevenue_BillionUSD', 'KeyProjects'], 'file': os.path.join(DATA_DIR, "countries.csv"), 'df': countries_df},
            'sites': {'cols': ['SiteName', 'CountryID', 'MineralID', 'Latitude', 'Longitude'], 'file': os.path.join(DATA_DIR, "sites.csv"), 'df': sites_df},
            'users': {'cols': ['Username', 'PasswordHash', 'RoleID', 'Email'], 'file': os.path.join(DATA_DIR, "users.csv"), 'df': users_df}
        }

        if source not in config:
            messagebox.showerror("Error", "Editing not supported.")
            return

        real_df = config[source]['df']
        cols = config[source]['cols']
        current_values = real_df.iloc[idx][cols].tolist()

        dialog = tk.Toplevel(window)
        dialog.title("Edit Record")
        dialog.geometry("520x500")
        dialog.configure(bg=COLORS['light_bg'])
        entries = {}

        canvas = tk.Canvas(dialog, bg=COLORS['light_bg'])
        scrollbar = ttk.Scrollbar(dialog, orient="vertical", command=canvas.yview)
        scrollable_frame = tk.Frame(canvas, bg=COLORS['light_bg'])
        scrollable_frame.bind("<Configure>", lambda e: canvas.configure(scrollregion=canvas.bbox("all")))
        canvas.create_window((0, 0), window=scrollable_frame, anchor="nw")
        canvas.configure(yscrollcommand=scrollbar.set)

        for i, col in enumerate(cols):
            tk.Label(scrollable_frame, text=col, bg=COLORS['light_bg'], font=("Segoe UI", 10, "bold")).grid(row=i, column=0, sticky='w', padx=15, pady=8)
            entry = tk.Entry(scrollable_frame, width=45, font=("Segoe UI", 10))
            entry.insert(0, str(current_values[i]))
            entry.grid(row=i, column=1, padx=15, pady=8)
            entries[col] = entry

        def save_changes():
            try:
                new_row = {}
                for col in cols:
                    val = entries[col].get().strip()
                    if col in ['MarketPriceUSD_per_tonne', 'GDP_BillionUSD', 'MiningRevenue_BillionUSD', 'Latitude', 'Longitude']:
                        new_row[col] = float(val)
                    elif col in ['RoleID']:
                        new_row[col] = str(val)
                    else:
                        new_row[col] = val
                for col, val in new_row.items():
                    real_df.at[idx, col] = val
                backup_csv(config[source]['file'])
                real_df.to_csv(config[source]['file'], index=False)
                messagebox.showinfo("Success", "✅ Record updated and backed up!")
                dialog.destroy()
                window.destroy()
                getattr(self, f"show_{source}")()
            except ValueError as ve:
                messagebox.showerror("Input Error", f"Invalid number:\n{ve}")
            except Exception as e:
                messagebox.showerror("Error", str(e))

        save_btn = tk.Button(dialog, text="💾 Save Changes", command=save_changes, bg=COLORS['success'], fg='white', font=("Segoe UI", 11, "bold"))
        save_btn.pack(pady=15)
        canvas.pack(side="left", fill="both", expand=True)
        scrollbar.pack(side="right", fill="y")

    def delete_record(self, window, df_display, source):
        tree = window.tree
        selected = tree.selection()
        if not selected:
            messagebox.showwarning("No Selection", "Please select a row to delete.")
            return
        idx = int(selected[0])

        if not messagebox.askyesno("⚠️ Confirm Delete", "Are you sure? This cannot be undone."):
            return

        file_map = {
            'minerals': (os.path.join(DATA_DIR, "minerals.csv"), minerals_df),
            'countries': (os.path.join(DATA_DIR, "countries.csv"), countries_df),
            'sites': (os.path.join(DATA_DIR, "sites.csv"), sites_df),
            'users': (os.path.join(DATA_DIR, "users.csv"), users_df)
        }

        if source in file_map:
            filepath, df = file_map[source]
            backup_csv(filepath)
            df.drop(idx, inplace=True)
            df.reset_index(drop=True, inplace=True)
            df.to_csv(filepath, index=False)
            messagebox.showinfo("Success", "✅ Record deleted and backed up!")
            window.destroy()
            getattr(self, f"show_{source}")()
        else:
            messagebox.showwarning("Error", "Deletion not supported.")

# Launch Application
if __name__ == "__main__":
    root = tk.Tk()
    app = MineralsApp(root)
    root.mainloop()