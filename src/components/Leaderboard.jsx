import React from 'react';

function Leaderboard({ players, scores, isFinal = false }) {
    const calculateTotalScore = (playerId) => {
        const playerScores = scores[playerId] || {};
        let total = 0;
        Object.values(playerScores).forEach(leg => {
            Object.values(leg).forEach(points => {
                total += (points || 0);
            });
        });
        return total;
    };

    const rankedPlayers = [...players].map(p => ({
        ...p,
        totalScore: calculateTotalScore(p.id)
    })).sort((a, b) => b.totalScore - a.totalScore);

    return (
        <div className="card">
            <h2>{isFinal ? 'Wyniki Końcowe' : 'Tabela Wyników'}</h2>
            <table style={{ width: '100%', borderCollapse: 'collapse' }}>
                <thead>
                    <tr style={{ textAlign: 'left', borderBottom: '1px solid var(--border-color)' }}>
                        <th style={{ padding: '1rem' }}>Pozycja</th>
                        <th style={{ padding: '1rem' }}>Gracz</th>
                        <th style={{ padding: '1rem', textAlign: 'right' }}>Punkty</th>
                    </tr>
                </thead>
                <tbody>
                    {rankedPlayers.map((p, index) => (
                        <tr key={p.id} style={{ borderBottom: '1px solid rgba(255,255,255,0.05)' }}>
                            <td style={{ padding: '1rem' }}>{index + 1}</td>
                            <td style={{ padding: '1rem' }}>{p.firstName} {p.lastName}</td>
                            <td style={{ padding: '1rem', textAlign: 'right', fontWeight: 'bold', color: 'var(--primary-color)' }}>
                                {p.totalScore}
                            </td>
                        </tr>
                    ))}
                </tbody>
            </table>
            {isFinal && (
                <button className="btn" onClick={() => window.location.reload()}>
                    Rozpocznij Nowe Mistrzostwa
                </button>
            )}
        </div>
    );
}

export default Leaderboard;
