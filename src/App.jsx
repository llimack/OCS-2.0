import React, { useState } from 'react';
import PlayerRegistration from './components/PlayerRegistration';
import GameScorer from './components/GameScorer';
import Leaderboard from './components/Leaderboard';

function App() {
  const [players, setPlayers] = useState([]);
  const [gamePhase, setGamePhase] = useState('registration'); // registration, game, summary
  // scores structure: { [playerId]: { [legIndex]: { [roundIndex]: score } } }
  const [scores, setScores] = useState({});

  const startGame = (registeredPlayers) => {
    if (registeredPlayers.length === 0) return;
    setPlayers(registeredPlayers);
    // Initialize scores
    const initialScores = {};
    registeredPlayers.forEach(p => {
      initialScores[p.id] = {};
    });
    setScores(initialScores);
    setGamePhase('game');
  };

  const updateScore = (playerId, leg, round, score) => {
    setScores(prev => ({
      ...prev,
      [playerId]: {
        ...prev[playerId],
        [leg]: {
          ...prev[playerId]?.[leg],
          [round]: score
        }
      }
    }));
  };

  const finishGame = () => {
    setGamePhase('summary');
  };

  return (
    <div className="app-container">
      <h1>OpenGuesser Scorer</h1>
      
      {gamePhase === 'registration' && (
        <PlayerRegistration onStartGame={startGame} />
      )}

      {gamePhase === 'game' && (
        <GameScorer 
          players={players} 
          scores={scores} 
          onUpdateScore={updateScore}
          onFinishGame={finishGame}
        />
      )}

      {gamePhase === 'summary' && (
         <Leaderboard players={players} scores={scores} isFinal={true} />
      )}
    </div>
  );
}

export default App;
