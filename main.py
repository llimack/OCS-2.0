import tkinter as tk
from tkinter import ttk, messagebox, colorchooser, filedialog
import customtkinter as ctk
import csv
import os
import json
from datetime import datetime
import matplotlib
matplotlib.use("TkAgg")
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg, NavigationToolbar2Tk
from matplotlib.figure import Figure
try:
    from game_watcher import GameWatcher
except ImportError:
    GameWatcher = None

# Configuration
ctk.set_appearance_mode("Dark")
ctk.set_default_color_theme("dark-blue")

class Player:
    def __init__(self, name, color=None, number=""):
        self.name = name
        self.color = color or "#1f6aa5" # Default nice blue
        self.number = number
        self.scores = []  # List of scores per round
        self.previous_rank = None # For trend calculation

    def total_score(self):
        return sum(self.scores)
    
    def get_cumulative_scores(self):
        cumulative = []
        total = 0
        for s in self.scores:
            total += s
            cumulative.append(total)
        return cumulative

class Tournament:
    def __init__(self):
        self.players = []
        self.current_leg = 1
        self.current_round = 1
        # Config: 6 Legs, 5 Rounds each
        self.max_legs = 6
        self.max_rounds = 5
        self.is_finished = False
        self.csv_filename = None

        self.leg_names = {
            1: "Azja",
            2: "Oceania",
            3: "Ameryka Południowa",
            4: "Ameryka Północna",
            5: "Afryka",
            6: "Europa"
        }

    def start_logging(self):
        # Create unique filename in Documents/OGC
        docs_dir = os.path.expanduser("~/Documents/OGC")
        if not os.path.exists(docs_dir):
            try:
                os.makedirs(docs_dir)
            except OSError as e:
                print(f"Error creating directory: {e}")
                # Fallback to current dir if fails
                docs_dir = "."
                
        timestamp = datetime.now().strftime("%Y-%m-%d_%H-%M-%S")
        self.csv_filename = os.path.join(docs_dir, f"results_{timestamp}.csv")
        self.save_to_csv() # Initial save with headers

    def save_to_csv(self):
        if not self.csv_filename:
            return False
            
        # Prepare data
        # Header: Player, Number, Color, Round 1, Round 2, ..., Total
        max_r_len = 0
        if self.players:
            max_r_len = max(len(p.scores) for p in self.players)
            
        header = ["Player", "Number", "Color"] + [f"Round {i+1}" for i in range(max_r_len)] + ["Total"]
        
        try:
            with open(self.csv_filename, mode='w', newline='', encoding='utf-8') as f:
                writer = csv.writer(f)
                writer.writerow(header)
                
                for p in self.players:
                    row = [p.name, p.number, p.color] + p.scores + [p.total_score()]
                    writer.writerow(row)
            
            # Update last save time
            self.last_save_time = datetime.now().strftime("%H:%M:%S")
            return True
        except Exception as e:
            print(f"Error saving CSV: {e}")
            return False

    def load_from_csv(self, filepath):
        try:
            with open(filepath, mode='r', encoding='utf-8') as f:
                reader = csv.reader(f)
                header = next(reader) # Player, Color, Round 1, Round 2...
                
                # Check header validity (basic check)
                if not header or header[0] != "Player":
                     raise ValueError("Nieprawidłowy format pliku CSV")
                
                # Detect columns (backward compatibility)
                has_color = (len(header) > 1 and "Color" in header)
                has_number = (len(header) > 1 and "Number" in header)
                # ignore Bold logic if it was present
                idx_bold = -1
                try: idx_bold = header.index("Bold")
                except ValueError: pass
                
                # Helper to find index
                def get_idx(col_name):
                    try: return header.index(col_name)
                    except ValueError: return -1
                
                idx_color = get_idx("Color")
                idx_number = get_idx("Number")
                
                self.players = []
                max_rounds_loaded = 0
                
                # Determine where scores start. Usually after the last metadata column.
                start_score_idx = 1
                if idx_color > start_score_idx: start_score_idx = idx_color
                if idx_number > start_score_idx: start_score_idx = idx_number
                if idx_bold > start_score_idx: start_score_idx = idx_bold
                start_score_idx += 1
                
                for row in reader:
                    if not row: continue
                    name = row[0]
                    
                    color = row[idx_color] if idx_color != -1 else "#1f6aa5"
                    number = row[idx_number] if idx_number != -1 else ""
                    
                    # Scores are from start_score_idx to -1 (Total)
                    score_strs = row[start_score_idx:-1]
                        
                    scores = [int(s) for s in score_strs if s]
                    
                    p = Player(name, color, number)
                    p.scores = scores
                    self.players.append(p)
                    
                    if len(scores) > max_rounds_loaded:
                        max_rounds_loaded = len(scores)
                
                # Restore state
                self.current_round = (max_rounds_loaded % self.max_rounds) + 1
                self.current_leg = (max_rounds_loaded // self.max_rounds) + 1
                if max_rounds_loaded >= (self.max_legs * self.max_rounds):
                    self.is_finished = True
                
                self.csv_filename = filepath
                return True
        except Exception as e:
            print(f"Error loading CSV: {e}")
            return False

    def add_player(self, name, color=None, number=""):
        if name and not any(p.name == name for p in self.players):
            self.players.append(Player(name, color, number))
            return True
        return False

    def record_round_scores(self, scores_dict):
        """
        scores_dict: {player_name (str): score (int)}
        """
        # 1. Update previous ranks based on CURRENT totals (before adding new scores)
        # Sort current state
        current_ranking = sorted(self.players, key=lambda p: p.total_score(), reverse=True)
        for idx, p in enumerate(current_ranking):
            p.previous_rank = idx + 1
            
        # 2. Add new scores
        for p in self.players:
            score = scores_dict.get(p.name, 0)
            p.scores.append(score)
        
        self.save_to_csv() # Auto-save
        
        # Advance counters
        self.current_round += 1
        if self.current_round > self.max_rounds:
            self.current_round = 1
            self.current_leg += 1
            
        if self.current_leg > self.max_legs:
            self.is_finished = True

    def revert_last_round(self):
        if self.current_round == 1 and self.current_leg == 1:
            return False # Nothing to revert
            
        # Backtrack counters
        self.current_round -= 1
        if self.current_round < 1:
            self.current_leg -= 1
            self.current_round = self.max_rounds
            
        self.is_finished = False # If we revert, we are not finished
        
        # Remove last score from each player
        for p in self.players:
            if p.scores:
                p.scores.pop()
                
        # Recalculate ranks (simplified: just clear previous_rank or recalculate based on new total)
        # Ideally we'd need history of ranks, but for now we just reset or approximate.
        # Let's just recalculate ranks for the *new* current state
        current_ranking = sorted(self.players, key=lambda p: p.total_score(), reverse=True)
        for idx, p in enumerate(current_ranking):
            p.previous_rank = idx + 1 # Approximate
            
        self.save_to_csv()
        return True

class OpenGuesserApp(ctk.CTk):
    def __init__(self):
        super().__init__()
        self.title("OpenGuesser Scorer")
        self.geometry("1400x800")
        
        self.tournament = Tournament()
        
        # Configure grid layout (1x2)
        self.grid_columnconfigure(1, weight=1)
        self.grid_rowconfigure(0, weight=1)

        # --- Left Side: Navigation / Pages ---
        self.left_frame = ctk.CTkFrame(self, width=500, corner_radius=0)
        self.left_frame.grid(row=0, column=0, sticky="nsew")
        self.left_frame.grid_rowconfigure(0, weight=1)
        self.left_frame.grid_columnconfigure(0, weight=1)
        
        # --- Right Side: Plot ---
        self.right_frame = ctk.CTkFrame(self, corner_radius=0, fg_color="#2b2b2b")
        self.right_frame.grid(row=0, column=1, sticky="nsew", padx=0, pady=0)
        
        # Initialize Matplotlib Figure
        self.plot_figure = Figure(figsize=(5, 5), dpi=100, facecolor="#2b2b2b")
        self.plot_ax = self.plot_figure.add_subplot(111)
        self.plot_ax.set_facecolor("#2b2b2b")
        
        # Initial Plot Style
        self.plot_ax.tick_params(colors='white', which='both')
        self.plot_ax.xaxis.label.set_color('white')
        self.plot_ax.yaxis.label.set_color('white')
        self.plot_ax.title.set_color('white')
        self.plot_ax.spines['bottom'].set_color('white')
        self.plot_ax.spines['top'].set_color('white') 
        self.plot_ax.spines['left'].set_color('white')
        self.plot_ax.spines['right'].set_color('white')
        
        self.canvas = FigureCanvasTkAgg(self.plot_figure, master=self.right_frame)
        self.canvas.draw()
        self.canvas.get_tk_widget().pack(side="top", fill="both", expand=True)
        
        # Toolbar (requires some hacks to look good in dark mode or just accept it)
        toolbar = NavigationToolbar2Tk(self.canvas, self.right_frame)
        toolbar.update()
        toolbar.config(background="#2b2b2b")
        for button in toolbar.winfo_children():
            button.config(background="#2b2b2b")
            
        self.canvas.get_tk_widget().pack(side="top", fill="both", expand=True)

        # --- Pages Management ---
        self.frames = {}
        for F in (RegistrationPage, ScoringPage, ResultsPage):
            page_name = F.__name__
            frame = F(parent=self.left_frame, controller=self)
            self.frames[page_name] = frame
            frame.grid(row=0, column=0, sticky="nsew")
        
        self.show_frame("RegistrationPage")
        self.update_plot()

    def show_frame(self, page_name):
        frame = self.frames[page_name]
        frame.tkraise()
        if hasattr(frame, "on_show"):
            frame.on_show()

    def update_plot(self):
        self.plot_ax.clear()
        self.plot_ax.set_title("Postęp Punktacji", color='white', fontsize=14)
        self.plot_ax.set_xlabel("Runda", color='white')
        self.plot_ax.set_ylabel("Punkty (Suma)", color='white')
        
        # Grid
        self.plot_ax.grid(True, axis='x', color='#444444', linestyle='--', alpha=0.7)
        self.plot_ax.grid(True, axis='y', color='#444444', linestyle=':', alpha=0.5)
        
        # Legs Lines
        for i in range(self.tournament.max_rounds, (self.tournament.max_legs * self.tournament.max_rounds) + 1, self.tournament.max_rounds):
            self.plot_ax.axvline(x=i, color='#e53935', linestyle='--', alpha=0.5, linewidth=1.5)
            # Leg Label
            leg_idx = (i // self.tournament.max_rounds) # This gives the leg that *finished* at i
            # But the line is at the end of leg X.
            # E.g. i=5 -> End of Leg 1 (Asia). i=10 -> End of Leg 2.
            
            # Text placement
            leg_name = self.tournament.leg_names.get(leg_idx, f"Leg {leg_idx}")
            self.plot_ax.text(i - 2.5,  self.plot_ax.get_ylim()[1], leg_name, 
                              color='#e53935', rotation=90, verticalalignment='top', alpha=0.7)

        # Plot Data
        max_round = 0
        for p in self.tournament.players:
            y_data = p.get_cumulative_scores()
            x_data = list(range(1, len(y_data) + 1))
            if x_data:
                max_round = max(max_round, x_data[-1])
            self.plot_ax.plot(x_data, y_data, marker='o', label=p.name, color=p.color, linewidth=2)
            
        # Force integer ticks on X axis
        from matplotlib.ticker import MaxNLocator
        if max_round > 0:
            self.plot_ax.xaxis.set_major_locator(MaxNLocator(integer=True))
            # Auto-zoom to current progress (with a bit of margin)
            self.plot_ax.set_xlim(left=0.5, right=max_round + 0.5)
        else:
            # Default empty view
             self.plot_ax.set_xlim(left=0, right=5)
            
        if self.tournament.players and self.tournament.players[0].scores:
            legend = self.plot_ax.legend(facecolor="#2b2b2b", edgecolor="white", labelcolor="white")
            
        self.canvas.draw()

class RegistrationPage(ctk.CTkFrame):
    def __init__(self, parent, controller):
        super().__init__(parent)
        self.controller = controller
        self.current_color = "#1f6aa5"
        
        ctk.CTkLabel(self, text="Rejestracja Graczy", font=("Roboto", 24, "bold")).pack(pady=30)
        
        input_frame = ctk.CTkFrame(self, fg_color="transparent")
        input_frame.pack(pady=10)
        
        # Name
        ctk.CTkLabel(input_frame, text="Imię:").grid(row=0, column=0, padx=5)
        self.name_entry = ctk.CTkEntry(input_frame, width=150)
        self.name_entry.grid(row=0, column=1, padx=5)
        
        # Number
        ctk.CTkLabel(input_frame, text="Nr:").grid(row=0, column=2, padx=5)
        self.number_entry = ctk.CTkEntry(input_frame, width=60)
        self.number_entry.grid(row=0, column=3, padx=5)
        
        self.name_entry.bind('<Return>', lambda e: self.add_player())
        
        # Color picker
        self.color_btn = ctk.CTkButton(input_frame, text="Kolor", width=60, fg_color=self.current_color, command=self.choose_color)
        self.color_btn.grid(row=0, column=4, padx=10)
        
        # Add Button
        ctk.CTkButton(input_frame, text="Dodaj", width=80, command=self.add_player).grid(row=0, column=5, padx=5)
        
        # Player List
        self.list_frame = ctk.CTkScrollableFrame(self, width=400, height=300, label_text="Zarejestrowani Gracze")
        self.list_frame.pack(pady=20)
        
        # Buttons
        ctk.CTkButton(self, text="Rozpocznij Mistrzostwa", command=self.start_tournament, 
                      font=("Roboto", 16, "bold"), height=50, fg_color="#2e7d32", hover_color="#1b5e20").pack(pady=10)
        
        ctk.CTkButton(self, text="Wczytaj Grę (CSV)", command=self.load_game, fg_color="#555555", hover_color="#333333").pack(pady=5)

    def choose_color(self):
        color = colorchooser.askcolor(color=self.current_color, title="Wybierz kolor")[1]
        if color:
            self.current_color = color
            self.color_btn.configure(fg_color=color)

    def add_player(self):
        name = self.name_entry.get().strip()
        number = self.number_entry.get().strip()
        
        if not name:
            return
        
        if self.controller.tournament.add_player(name, self.current_color, number):
            self.refresh_list()
            self.name_entry.delete(0, tk.END)
            self.number_entry.delete(0, tk.END)
            self.controller.update_plot()
        else:
            messagebox.showwarning("Błąd", "Taki gracz już istnieje lub nazwa jest pusta.")

    def refresh_list(self):
        for widget in self.list_frame.winfo_children():
            widget.destroy()
            
        for p in self.controller.tournament.players:
            row = ctk.CTkFrame(self.list_frame, fg_color="transparent")
            row.pack(fill="x", pady=2)
            lbl_color = ctk.CTkLabel(row, text="  ", fg_color=p.color, corner_radius=5, width=20)
            lbl_color.pack(side="left", padx=5)
            
            p_text = f"{p.name}"
            if p.number: p_text = f"#{p.number} {p_text}"
            ctk.CTkLabel(row, text=p_text).pack(side="left")

    def start_tournament(self):
        if not self.controller.tournament.players:
            messagebox.showwarning("Błąd", "Dodaj przynajmniej jednego gracza!")
            return
        
        self.controller.tournament.start_logging()
        self.controller.show_frame("ScoringPage")

    def load_game(self):
        initial_dir = os.path.expanduser("~/Documents/OGC")
        if not os.path.exists(initial_dir):
            initial_dir = "."
        
        self.update_idletasks()
        filepath = filedialog.askopenfilename(initialdir=initial_dir, filetypes=[("CSV Files", "*.csv")])
        
        if not filepath:
            return
        
        self.after(200, lambda: self._process_load(filepath))

    def _process_load(self, filepath):
        if self.controller.tournament.load_from_csv(filepath):
            self.controller.show_frame("ScoringPage")
            self.controller.update_plot()
            # self.refresh_list() # Not on this page
            messagebox.showinfo("Sukces", "Gra wczytana pomyślnie!")
        else:
            messagebox.showerror("Błąd", "Nie udało się wczytać pliku.")

class ScoringPage(ctk.CTkFrame):
    def __init__(self, parent, controller):
        super().__init__(parent)
        self.controller = controller
        self.entries = {} 
        
        self.header_label = ctk.CTkLabel(self, text="", font=("Roboto", 20, "bold"))
        self.header_label.pack(pady=20)
        
        # Backup status label
        self.backup_status_label = ctk.CTkLabel(self, text="", font=("Roboto", 10), text_color="#888888")
        self.backup_status_label.pack(pady=(0, 10))
        
        # Main content area
        self.content_frame = ctk.CTkFrame(self, fg_color="transparent")
        self.content_frame.pack(fill="both", expand=True, padx=20)
        
        # Scorers List
        self.scroll_frame = ctk.CTkScrollableFrame(self.content_frame, label_text="Wprowadź Wyniki")
        self.scroll_frame.pack(side="left", fill="both", expand=True, padx=(0, 10))
        
        # Right sidebar (Buttons + Table)
        self.sidebar = ctk.CTkFrame(self.content_frame, width=250, fg_color="transparent")
        self.sidebar.pack(side="right", fill="y", padx=(10, 0))
        
        # Buttons
        ctk.CTkButton(self.sidebar, text="Zatwierdź rundę", command=self.submit_scores,
                      font=("Roboto", 14, "bold"), fg_color="#1976d2", hover_color="#1565c0").pack(fill="x", pady=5)
        
        ctk.CTkButton(self.sidebar, text="Cofnij", command=self.undo_round,
                      font=("Roboto", 12), fg_color="#757575", hover_color="#616161").pack(fill="x", pady=5)
        
        if GameWatcher:
            self.watcher_btn = ctk.CTkButton(self.sidebar, text="Start Watcher", command=self.toggle_watcher,
                                           fg_color="#f57c00", hover_color="#ef6c00")
            self.watcher_btn.pack(fill="x", pady=5)
        
        self.watcher = None
        
        # Standings Table (Treeview needs custom styling for Dark Mode)l(self, text="Tabela na żywo", font=("Helvetica", 14, "bold")).pack(pady=(20, 5))
        
        # Treeview setup
        cols = ("rank", "trend", "name", "score", "diff")
        self.tree = ttk.Treeview(self, columns=cols, show="headings", height=8)
        self.tree.heading("rank", text="M-ce")
        self.tree.heading("trend", text="Trend")
        self.tree.heading("name", text="Gracz")
        self.tree.heading("score", text="PKT")
        self.tree.heading("diff", text="Strata")
        
        self.tree.column("rank", width=40, anchor="center")
        self.tree.column("trend", width=40, anchor="center")
        self.tree.column("name", width=180, anchor="w")
        self.tree.column("score", width=80, anchor="center")
        self.tree.column("diff", width=80, anchor="center")
        
        self.tree.tag_configure('up', foreground='green')
        self.tree.tag_configure('down', foreground='red')
        self.tree.tag_configure('neutral', foreground='black')
        
        self.tree.pack(fill="x", padx=20, pady=10)

    def update_standings(self):
        # Clear current items
        for item in self.tree.get_children():
            self.tree.delete(item)
            
        t = self.controller.tournament
        # Sort players by score
        sorted_players = sorted(t.players, key=lambda p: p.total_score(), reverse=True)
        
        previous_score = None
        
        for idx, p in enumerate(sorted_players):
            current_rank = idx + 1
            score = p.total_score()
            
            # Diff calculation
            diff_str = "-"
            if idx > 0 and previous_score is not None:
                diff = previous_score - score
                diff_str = f"-{diff}"
            
            # Trend calculation
            trend_symbol = "-"
            trend_tag = "neutral"
            
            if p.previous_rank is not None:
                if current_rank < p.previous_rank:
                    trend_symbol = "▲" # Up (better rank)
                    trend_tag = "up"
                elif current_rank > p.previous_rank:
                    trend_symbol = "▼" # Down (worse rank)
                    trend_tag = "down"
            
            # Name formatting
            display_name = p.name
            if p.number:
                display_name = f"#{p.number} {display_name}"
            
            self.tree.insert("", "end", values=(current_rank, trend_symbol, display_name, score, diff_str), tags=(trend_tag,))
            
            previous_score = score # Update for next iteration

    def on_show(self):
        # Refresh UI based on current state
        t = self.controller.tournament
        if t.is_finished:
            self.controller.show_frame("ResultsPage")
            return
            
        leg_name = t.leg_names.get(t.current_leg, f"Gem {t.current_leg}")
        self.header_label.configure(text=f"{leg_name} | Runda {t.current_round} / {t.max_rounds}")
        
        # Update backup status
        if t.csv_filename:
            filename = os.path.basename(t.csv_filename)
            save_time = getattr(t, 'last_save_time', 'nigdy')
            self.backup_status_label.configure(text=f"Backup: {filename} | Ostatni zapis: {save_time}")
        
        # Use after() to safely rebuild widgets
        self.after(10, self._rebuild_inputs)
            
        self.update_standings()

    def _rebuild_inputs(self):
        t = self.controller.tournament
        
        # Refill player inputs
        for widget in self.scroll_frame.winfo_children():
            widget.destroy()
        
        self.entries = {}

        for player in t.players:
            row = ctk.CTkFrame(self.scroll_frame, fg_color="transparent")
            row.pack(fill="x", pady=5)
            
            # Badge
            lbl = ctk.CTkLabel(row, text="  ", fg_color=player.color, width=15, corner_radius=4)
            lbl.pack(side="left", padx=5)
            
            ctk.CTkLabel(row, text=player.name, width=150, anchor="w", font=("Roboto", 14)).pack(side="left")
            
            ent = ctk.CTkEntry(row, width=100, placeholder_text="0")
            ent.pack(side="left", padx=10)
            ent.bind('<Return>', lambda e: self.submit_scores())
            self.entries[player.name] = ent
            
        # Focus first entry
        if t.players:
            first_key = t.players[0].name
            self.entries[first_key].focus_set() # Update table on show

    def submit_scores(self):
        scores = {}
        try:
            for name, entry in self.entries.items():
                val_str = entry.get().strip()
                if not val_str:
                    raise ValueError(f"Brak wyniku dla gracza {name}")
                val = int(val_str)
                scores[name] = val
        except ValueError as e:
            messagebox.showerror("Błąd danych", f"Nieprawidłowa wartość: {e}\nWpisz liczby całkowite.")
            return

        self.controller.tournament.record_round_scores(scores)
        self.controller.update_plot()
        
        if self.controller.tournament.is_finished:
            self.controller.show_frame("ResultsPage")
        else:
            self.on_show() # This will refresh backup status too # Refresh for next round and update standings

    def undo_round(self):
        if self.controller.tournament.revert_last_round():
            # Use after() to avoid macOS crash with messagebox
            self.after(100, self._complete_undo)
        else:
            # Can't undo - just do nothing or show in status
            pass
    
    def _complete_undo(self):
        self.controller.update_plot()
        self.on_show()

    def toggle_watcher(self):
        if not self.watcher:
            # Start
            self.watcher = GameWatcher(self.on_watcher_update, 
                                     error_callback=lambda msg: print(f"Watcher Error: {msg}"))
            self.watcher.start_monitoring()
            self.watcher_btn.config(text="Stop Watcher", bg="#f44336")
        else:
            # Stop
            self.watcher.stop()
            self.watcher = None
            self.watcher_btn.config(text="Start Watcher", bg="#ff9800")

    def on_watcher_update(self, data):
        # Thread-safe UI update
        self.after(0, lambda: self._apply_scraped_data(data))

    def _apply_scraped_data(self, data):
        # data: [{'name': '...', 'score': 123}, ...]
        print(f"Received data: {data}")
        
        count = 0
        for item in data:
            scraped_name = item.get('name', '').lower()
            score = item.get('score', 0)
            
            # Simple fuzzy match attempts
            matched = False
            for player_name, entry in self.entries.items():
                if player_name.lower() in scraped_name or scraped_name in player_name.lower():
                    entry.delete(0, tk.END)
                    entry.insert(0, str(score))
                    matched = True
                    count += 1
                    break
            
            if not matched:
                print(f"Could not match player: {item.get('name')}")

        if count > 0:
            messagebox.showinfo("Watcher", f"Zaktualizowano wyniki dla {count} graczy.")

class ResultsPage(tk.Frame):
    def __init__(self, parent, controller):
        super().__init__(parent)
        self.controller = controller
        
        tk.Label(self, text="Wyniki Końcowe", font=("Helvetica", 24, "bold"), fg="#d32f2f").pack(pady=20)
        
        self.results_text = tk.Text(self, font=("Courier", 12), width=60, height=20)
        self.results_text.pack(pady=10)
        
        tk.Button(self, text="Zamknij", command=controller.quit).pack(pady=20)

    def on_show(self):
        t = self.controller.tournament
        # Sort players by total score descending
        sorted_players = sorted(t.players, key=lambda p: p.total_score(), reverse=True)
        
        self.results_text.config(state="normal")
        self.results_text.delete(1.0, tk.END)
        
        header = f"{'M-ce':<6} {'Gracz':<30} {'Suma PKT':<10}\n"
        self.results_text.insert(tk.END, header)
        self.results_text.insert(tk.END, "-"*50 + "\n")
        
        for idx, p in enumerate(sorted_players, start=1):
            line = f"{idx:<6} {p.name:<30} {p.total_score():<10}\n"
            self.results_text.insert(tk.END, line)
            
        self.results_text.config(state="disabled")

if __name__ == "__main__":
    app = OpenGuesserApp()
    app.mainloop()
