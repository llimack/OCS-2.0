import streamlit as st
import matplotlib.pyplot as plt
import pandas as pd
import csv
import os
from datetime import datetime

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
        current_ranking = sorted(self.players, key=lambda p: p.total_score(), reverse=True)
        for idx, p in enumerate(current_ranking):
            p.previous_rank = idx + 1
            
        for p in self.players:
            score = scores_dict.get(p.name, 0)
            p.scores.append(score)
        
        self.save_to_csv()
        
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
                'Miejsce': current_rank,
                'Trend': trend_symbol,
                'Gracz': display_name,
                'Punkty': score,
                'Strata': diff_str
            })
            
            previous_score = score
            
        return standings

# ============================================================================
# PLOTTING FUNCTION
# ============================================================================

def plot_progress(tournament):
    fig, ax = plt.subplots(figsize=(10, 6), facecolor='#2b2b2b')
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
        from matplotlib.ticker import MaxNLocator
        ax.xaxis.set_major_locator(MaxNLocator(integer=True))
        ax.set_xlim(left=0.5, right=max_round + 0.5)
    else:
        ax.set_xlim(left=0, right=5)
    
    if tournament.players and tournament.players[0].scores:
        ax.legend(facecolor="#2b2b2b", edgecolor="white", labelcolor="white")
    
    return fig

# ============================================================================
# STREAMLIT APP
# ============================================================================

# Page config
st.set_page_config(page_title="OpenGuesser Scorer", page_icon="🌍", layout="wide")

# Initialize session state
if 'tournament' not in st.session_state:
    st.session_state.tournament = Tournament()
if 'page' not in st.session_state:
    st.session_state.page = "register"

tournament = st.session_state.tournament

# Sidebar
with st.sidebar:
    st.title("🌍 OpenGuesser Scorer")
    st.write(f"**Strona:** {st.session_state.page}")
    
    if tournament.players:
        st.write(f"**Gracze:** {len(tournament.players)}")
        if tournament.csv_filename:
            st.caption(f"Backup: {os.path.basename(tournament.csv_filename)}")
            if tournament.last_save_time:
                st.caption(f"Ostatni zapis: {tournament.last_save_time}")

# ============================================================================
# REGISTRATION PAGE
# ============================================================================

if st.session_state.page == "register":
    st.title("Rejestracja Graczy")
    
    col1, col2 = st.columns([1, 1])
    
    with col1:
        st.subheader("Dodaj Gracza")
        with st.form("add_player_form"):
            name = st.text_input("Imię", key="player_name")
            number = st.text_input("Numer (opcjonalnie)", key="player_number")
            color = st.color_picker("Kolor", "#1f6aa5", key="player_color")
            
            if st.form_submit_button("Dodaj gracza"):
                if not name:
                    st.error("Nazwa gracza nie może być pusta")
                elif tournament.add_player(name, color, number):
                    st.success(f"Dodano gracza: {name}")
                    st.rerun()
                else:
                    st.error("Taki gracz już istnieje")
    
    with col2:
        st.subheader(f"Zarejestrowani Gracze ({len(tournament.players)})")
        if tournament.players:
            players_data = []
            for p in tournament.players:
                display_name = f"#{p.number} {p.name}" if p.number else p.name
                players_data.append({
                    'Kolor': f'<span style="background-color:{p.color}; padding:5px 15px; border-radius:3px;">&nbsp;</span>',
                    'Gracz': display_name
                })
            
            df = pd.DataFrame(players_data)
            st.markdown(df.to_html(escape=False, index=False), unsafe_allow_html=True)
        else:
            st.info("Brak zarejestrowanych graczy")
    
    if tournament.players:
        st.markdown("---")
        if st.button("🏆 Rozpocznij Mistrzostwa", type="primary", use_container_width=True):
            tournament.start_logging()
            st.session_state.page = "scoring"
            st.success("Mistrzostwa rozpoczęte!")
            st.rerun()

# ============================================================================
# SCORING PAGE
# ============================================================================

elif st.session_state.page == "scoring":
    if tournament.is_finished:
        st.session_state.page = "results"
        st.rerun()
    
    leg_name = tournament.leg_names.get(tournament.current_leg, f"Gem {tournament.current_leg}")
    st.title(f"{leg_name}")
    st.subheader(f"Runda {tournament.current_round} / {tournament.max_rounds}")
    
    col1, col2 = st.columns([2, 1])
    
    with col1:
        st.markdown("### Wprowadź Wyniki")
        
        with st.form("scores_form"):
            scores = {}
            for player in tournament.players:
                display_name = f"#{player.number} {player.name}" if player.number else player.name
                col_badge, col_input = st.columns([1, 4])
                with col_badge:
                    st.markdown(f'<div style="background-color:{player.color}; width:30px; height:30px; border-radius:4px;"></div>', 
                              unsafe_allow_html=True)
                with col_input:
                    scores[player.name] = st.number_input(
                        f"Wynik dla {display_name}", 
                        min_value=0, 
                        step=1, 
                        key=f"score_{player.name}"
                    )
            
            col_submit, col_undo = st.columns([3, 1])
            with col_submit:
                submit = st.form_submit_button("✓ Zatwierdź rundę", type="primary", use_container_width=True)
            with col_undo:
                undo = st.form_submit_button("↶ Cofnij", use_container_width=True)
            
            if submit:
                tournament.record_round_scores(scores)
                st.success("Runda zatwierdzona!")
                st.rerun()
            
            if undo:
                if tournament.revert_last_round():
                    st.success("Ostatnia runda została cofnięta")
                    st.rerun()
                else:
                    st.error("Nie można cofnąć (to jest początek gry)")
        
        st.markdown("### Tabela na żywo")
        standings = tournament.get_standings()
        if standings:
            df_standings = pd.DataFrame(standings)
            st.dataframe(df_standings, use_container_width=True, hide_index=True)
    
    with col2:
        st.markdown("### Wykres Postępu")
        if tournament.players and any(p.scores for p in tournament.players):
            fig = plot_progress(tournament)
            st.pyplot(fig)
            plt.close(fig)
        else:
            st.info("Brak danych do wykresu")

# ============================================================================
# RESULTS PAGE
# ============================================================================

elif st.session_state.page == "results":
    st.title("🏆 Wyniki Końcowe")
    
    sorted_players = sorted(tournament.players, key=lambda p: p.total_score(), reverse=True)
    
    col1, col2 = st.columns([1, 2])
    
    with col1:
        st.subheader("Klasyfikacja Końcowa")
        results_data = []
        for idx, p in enumerate(sorted_players, 1):
            medal = ""
            if idx == 1:
                medal = "🥇"
            elif idx == 2:
                medal = "🥈"
            elif idx == 3:
                medal = "🥉"
            else:
                medal = str(idx)
            
            display_name = f"#{p.number} {p.name}" if p.number else p.name
            results_data.append({
                'M-ce': medal,
                'Gracz': display_name,
                'Suma PKT': p.total_score()
            })
        
        df_results = pd.DataFrame(results_data)
        st.dataframe(df_results, use_container_width=True, hide_index=True)
        
        if st.button("🔄 Nowy Turniej", type="primary", use_container_width=True):
            st.session_state.tournament = Tournament()
            st.session_state.page = "register"
            st.rerun()
    
    with col2:
        st.subheader("Wykres Końcowy")
        fig = plot_progress(tournament)
        st.pyplot(fig)
        plt.close(fig)

if __name__ == "__main__":
    pass
