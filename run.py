"""Convenience launcher: `python run.py` starts the FastAPI backend with
uvicorn. Run the Streamlit dashboard separately with:
    streamlit run frontend/app.py
(the two are separate processes, same as any FastAPI + Streamlit app)."""
import uvicorn

if __name__ == "__main__":
    uvicorn.run("backend.main:app", host="0.0.0.0", port=8000, reload=True)
