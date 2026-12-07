
import React from 'react';
import { createRoot } from 'react-dom/client';
import AeroShards from './components/AeroShards';

function FlaskAeroShards() {
  return (
    <div
      style={{
        position: 'fixed',
        inset: 0,
        zIndex: 0,
        pointerEvents: 'none'
      }}
    >
      <AeroShards
        shardColor="#896ABD"
        accentColor="#A855F7"
        backgroundColor="transparent"
        count={1300}
        speed={1}
        mouseInteraction={true}
      />
    </div>
  );
}

const rootElement = document.getElementById('aero-shards-root');

if (rootElement) {
  createRoot(rootElement).render(<FlaskAeroShards />);
}
