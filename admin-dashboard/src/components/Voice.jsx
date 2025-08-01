import React, { useEffect } from 'react';

export default function Voice({ onSurveyComplete, onLogin }) {
  useEffect(() => {
    const handleMessage = (event) => {
      if (event.data.type === 'surveyComplete') {
        onSurveyComplete(event.data.matchResult);
      }
    };
    window.addEventListener('message', handleMessage);
    return () => window.removeEventListener('message', handleMessage);
  }, [onSurveyComplete]);

  return (
    <div className="flex items-center justify-center min-h-screen bg-gradient-to-b from-blue-100 to-white">
      <iframe
        src="/voice.html"
        title="Voice Survey"
        className="w-full max-w-3xl h-[90vh] border-0 rounded shadow-lg"
      ></iframe>
    </div>
  );
}