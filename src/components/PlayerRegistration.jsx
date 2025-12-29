import React, { useState } from 'react';

function PlayerRegistration({ onStartGame }) {
    const [firstName, setFirstName] = useState('');
    const [lastName, setLastName] = useState('');
    const [registeredPlayers, setRegisteredPlayers] = useState([]);

    const handleAddPlayer = (e) => {
        e.preventDefault();
        if (!firstName.trim() || !lastName.trim()) return;

        const newPlayer = {
            id: Date.now().toString(),
            firstName: firstName.trim(),
            lastName: lastName.trim()
        };

        setRegisteredPlayers([...registeredPlayers, newPlayer]);
        setFirstName('');
        setLastName('');
    };

    return (
        <div className="card">
            <h2>Rejestracja Graczy</h2>
            <form onSubmit={handleAddPlayer}>
                <div className="input-group">
                    <input
                        type="text"
                        placeholder="Imię"
                        value={firstName}
                        onChange={(e) => setFirstName(e.target.value)}
                    />
                </div>
                <div className="input-group">
                    <input
                        type="text"
                        placeholder="Nazwisko"
                        value={lastName}
                        onChange={(e) => setLastName(e.target.value)}
                    />
                </div>
                <button type="submit" className="btn btn-secondary">Dodaj Gracza</button>
            </form>

            {registeredPlayers.length > 0 && (
                <div style={{ marginTop: '2rem' }}>
                    <h3>Zarejestrowani gracze ({registeredPlayers.length})</h3>
                    <ul className="player-list">
                        {registeredPlayers.map(p => (
                            <li key={p.id}>
                                <span>{p.firstName} {p.lastName}</span>
                            </li>
                        ))}
                    </ul>

                    <button className="btn" onClick={() => onStartGame(registeredPlayers)}>
                        Rozpocznij Mistrzostwa
                    </button>
                </div>
            )}
        </div>
    );
}

export default PlayerRegistration;
