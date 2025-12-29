import React, { useState } from 'react';

function GameScorer({ players, scores, onUpdateScore, onFinishGame }) {
    const [currentLeg, setCurrentLeg] = useState(1);
    const [currentRound, setCurrentRound] = useState(1);
    const [roundScores, setRoundScores] = useState({});

    const handleScoreChange = (playerId, value) => {
        setRoundScores(prev => ({
            ...prev,
            [playerId]: value
        }));
    };

    const handleNext = () => {
        // Save scores for current round
        players.forEach(p => {
            const score = parseInt(roundScores[p.id]) || 0;
            onUpdateScore(p.id, currentLeg, currentRound, score);
        });

        // Clear local inputs
        setRoundScores({});

        // Advance game state
        if (currentRound < 5) {
            setCurrentRound(currentRound + 1);
        } else {
            if (currentLeg < 6) {
                setCurrentLeg(currentLeg + 1);
                setCurrentRound(1);
            } else {
                onFinishGame();
            }
        }
    };

    return (
        <div className="card">
            <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '1rem' }}>
                <h2>Leg {currentLeg} / 6</h2>
                <span style={{ fontSize: '1.2rem', fontWeight: 'bold', color: 'var(--accent-color)' }}>
                    Runda {currentRound} / 5
                </span>
            </div>

            <div className="scorers-container">
                {players.map(p => (
                    <div key={p.id} className="score-grid">
                        <span style={{ fontSize: '1.1rem' }}>{p.firstName} {p.lastName}</span>
                        <input
                            type="number"
                            placeholder="0"
                            value={roundScores[p.id] || ''}
                            onChange={(e) => handleScoreChange(p.id, e.target.value)}
                            style={{ width: '100px' }}
                            autoFocus={players[0].id === p.id} // Autofocus first player
                        />
                    </div>
                ))}
            </div>

            <button className="btn" onClick={handleNext}>
                {currentRound === 5 && currentLeg === 6 ? 'Zakończ Mistrzostwa' :
                    currentRound === 5 ? 'Zakończ Leg ' + currentLeg : 'Następna Runda'}
            </button>
        </div>
    );
}

export default GameScorer;
