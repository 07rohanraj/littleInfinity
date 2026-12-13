"""Supported local-only launch entry point with private access logging disabled."""
def main() -> None:
    import uvicorn
    from .app import create_app
    uvicorn.run(create_app(),host="127.0.0.1",port=8000,access_log=False)


if __name__=="__main__":main()
