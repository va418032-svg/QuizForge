import{createRoot}from'react-dom/client';
import{HashRouter}from'react-router-dom';
import App from'./App';
import{StoreProvider}from'./hooks/useStore';
import'./index.css';
createRoot(document.getElementById('root')!).render(<StoreProvider><HashRouter><App/></HashRouter></StoreProvider>);
