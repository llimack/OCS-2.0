from flask import Flask, render_template, request, redirect, url_for, flash, send_file
import csv
import os
from datetime import datetime
import matplotlib
matplotlib.use('Agg')  # Non-interactive backend
import matplotlib.pyplot as plt
from matplotlib.figure import Figure
from matplotlib.ticker import MaxNLocator
import io

app = Flask(__name__)
app.secret_key = 'openguesser-secret-key-change-in-production'

# ============================================================================
# CORE CLASSES (extracted from main.py, tkinter dependencies removed)
# ============================================================================

class Player:
    def __init__(self, name, color=None, number=""):
        self.name = name
        self.color = color or "#1f6aa5"
        self.number = number
        self.scores = []
        self.previous_rank = None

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
        self.max_legs = 6
        self.max_rounds = 5
        self.is_finished = False
        self.csv_filename = None
        self.last_save_time = None
        
        self.leg_names = {
            1: "Azja",
            2: "Oceania",
            3: "Ameryka Południowa",
            4: "Ameryka Północna",
            5: "Afryka",
            6: "Europa"
        }

    def start_logging(self):
        docs_dir = os.path.expanduser("~/Documents/OGC")
        if not os.path.exists(docs_dir):
            try:
                os.makedirs(docs_dir)
            except OSError as e:
                print(f"Error creating directory: {e}")
                docs_dir = "."
                
        timestamp = datetime.now().strftime("%Y-%m-%d_%H-%M-%S")
        self.csv_filename = os.path.join(docs_dir, f"results_{timestamp}.csv")
        self.save_to_csv()

    def save_to_csv(self):
        if not self.csv_filename:
            return False
            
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
            
            self.last_save_time = datetime.now().strftime("%H:%M:%S")
            return True
        except Exception as e:
            print(f"Error saving CSV: {e}")
            return False

    def add_player(self, name, color=None, number=""):
        if name and not any(p.name == name for p in self.players):
            self.players.append(Player(name, color, number))
            return True
        return False

    def record_round_scores(self, scores_dict):
        # Update previous ranks
        current_ranking = sorted(self.players, key=lambda p: p.total_score(), reverse=True)
        for idx, p in enumerate(current_ranking):
            p.previous_rank = idx + 1
            
        # Add new scores
        for p in self.players:
            score = scores_dict.get(p.name, 0)
            p.scores.append(score)
        
        self.save_to_csv()
        
        # Advance counters
        self.current_round += 1
        if self.current_round > self.max_rounds:
            self.current_round = 1
            self.current_leg += 1
            
        if self.current_leg > self.max_legs:
            self.is_finished = True

    def revert_last_round(self):
        if self.current_round == 1 and self.current_leg == 1:
            return False
            
        self.current_round -= 1
        if self.current_round < 1:
            self.current_leg -= 1
            self.current_round = self.max_rounds
            
        self.is_finished = False
        
        for p in self.players:
            if p.scores:
                p.scores.pop()
                
        current_ranking = sorted(self.players, key=lambda p: p.total_score(), reverse=True)
        for idx, p in enumerate(current_ranking):
            p.previous_rank = idx + 1
            
        self.save_to_csv()
        return True

    def get_standings(self):
        sorted_players = sorted(self.players, key=lambda p: p.total_score(), reverse=True)
        standings = []
        previous_score = None
        
        for idx, p in enumerate(sorted_players):
            current_rank = idx + 1
            score = p.total_score()
            
            diff_str = "-"
            if idx > 0 and previous_score is not None:
                diff = previous_score - score
                diff_str = f"-{diff}"
            
            trend_symbol = "-"
            if p.previous_rank is not None:
                if current_rank < p.previous_rank:
                    trend_symbol = "▲"
                elif current_rank > p.previous_rank:
                    trend_symbol = "▼"
            
            display_name = p.name
            if p.number:
                display_name = f"#{p.number} {display_name}"
            
            standings.append({
                'rank': current_rank,
                'trend': trend_symbol,
                'name': display_name,
                'score': score,
                'diff': diff_str,
                'color': p.color
            })
            
            previous_score = score
            
        return standings

# Global tournament instance
tournament = Tournament()

# ============================================================================
# ROUTES
# ============================================================================

@app.route('/')
@app.route('/register')
def register():
    return render_template('register.html', players=tournament.players)

@app.route('/add_player', methods=['POST'])
def add_player():
    name = request.form.get('name', '').strip()
    number = request.form.get('number', '').strip()
    color = request.form.get('color', '#1f6aa5')
    
    if not name:
        flash('Nazwa gracza nie może być pusta', 'error')
    elif tournament.add_player(name, color, number):
        flash(f'Dodano gracza: {name}', 'success')
    else:
        flash('Taki gracz już istnieje', 'error')
    
    return redirect(url_for('register'))

@app.route('/start_tournament', methods=['POST'])
def start_tournament():
    if not tournament.players:
        flash('Dodaj przynajmniej jednego gracza!', 'error')
        return redirect(url_for('register'))
    
    tournament.start_logging()
    flash('Mistrzostwa rozpoczęte!', 'success')
    return redirect(url_for('scoring'))

@app.route('/scoring')
def scoring():
    if not tournament.players:
        flash('Najpierw zarejestruj graczy', 'error')
        return redirect(url_for('register'))
    
    if tournament.is_finished:
        return redirect(url_for('results'))
    
    leg_name = tournament.leg_names.get(tournament.current_leg, f"Gem {tournament.current_leg}")
    standings = tournament.get_standings()
    
    backup_info = None
    if tournament.csv_filename:
        filename = os.path.basename(tournament.csv_filename)
        save_time = tournament.last_save_time or 'nigdy'
        backup_info = f"Backup: {filename} | Ostatni zapis: {save_time}"
    
    return render_template('scoring.html', 
                         tournament=tournament,
                         leg_name=leg_name,
                         standings=standings,
                         backup_info=backup_info)

@app.route('/submit_scores', methods=['POST'])
def submit_scores():
    scores = {}
    try:
        for player in tournament.players:
            val_str = request.form.get(f'score_{player.name}', '').strip()
            if not val_str:
                flash(f'Brak wyniku dla gracza {player.name}', 'error')
                return redirect(url_for('scoring'))
            scores[player.name] = int(val_str)
    except ValueError:
        flash('Nieprawidłowa wartość. Wpisz liczby całkowite.', 'error')
        return redirect(url_for('scoring'))
    
    tournament.record_round_scores(scores)
    flash('Runda zatwierdzona!', 'success')
    
    if tournament.is_finished:
        return redirect(url_for('results'))
    
    return redirect(url_for('scoring'))

@app.route('/undo_round', methods=['POST'])
def undo_round():
    if tournament.revert_last_round():
        flash('Ostatnia runda została cofnięta', 'success')
    else:
        flash('Nie można cofnąć (to jest początek gry)', 'error')
    
    return redirect(url_for('scoring'))

@app.route('/results')
def results():
    sorted_players = sorted(tournament.players, key=lambda p: p.total_score(), reverse=True)
    return render_template('results.html', players=sorted_players)

@app.route('/plot.png')
def plot():
    fig = Figure(figsize=(10, 6), dpi=100, facecolor='#2b2b2b')
    ax = fig.add_subplot(111)
    ax.set_facecolor('#2b2b2b')
    
    # Styling
    ax.tick_params(colors='white', which='both')
    ax.xaxis.label.set_color('white')
    ax.yaxis.label.set_color('white')
    ax.title.set_color('white')
    for spine in ax.spines.values():
        spine.set_color('white')
    
    ax.set_title("Postęp Punktacji", color='white', fontsize=14)
    ax.set_xlabel("Runda", color='white')
    ax.set_ylabel("Punkty (Suma)", color='white')
    
    # Grid
    ax.grid(True, axis='x', color='#444444', linestyle='--', alpha=0.7)
    ax.grid(True, axis='y', color='#444444', linestyle=':', alpha=0.5)
    
    # Leg lines
    for i in range(tournament.max_rounds, (tournament.max_legs * tournament.max_rounds) + 1, tournament.max_rounds):
        ax.axvline(x=i, color='#e53935', linestyle='--', alpha=0.5, linewidth=1.5)
        leg_idx = i // tournament.max_rounds
        leg_name = tournament.leg_names.get(leg_idx, f"Leg {leg_idx}")
        ax.text(i - 2.5, ax.get_ylim()[1], leg_name, 
                color='#e53935', rotation=90, verticalalignment='top', alpha=0.7)
    
    # Plot data
    max_round = 0
    for p in tournament.players:
        y_data = p.get_cumulative_scores()
        x_data = list(range(1, len(y_data) + 1))
        if x_data:
            max_round = max(max_round, x_data[-1])
        ax.plot(x_data, y_data, marker='o', label=p.name, color=p.color, linewidth=2)
    
    if max_round > 0:
        ax.xaxis.set_major_locator(MaxNLocator(integer=True))
        ax.set_xlim(left=0.5, right=max_round + 0.5)
    else:
        ax.set_xlim(left=0, right=5)
    
    if tournament.players and tournament.players[0].scores:
        ax.legend(facecolor="#2b2b2b", edgecolor="white", labelcolor="white")
    
    # Save to BytesIO
    img = io.BytesIO()
    fig.savefig(img, format='png', facecolor='#2b2b2b')
    img.seek(0)
    plt.close(fig)
    
    return send_file(img, mimetype='image/png')

if __name__ == '__main__':
    app.run(debug=True)
