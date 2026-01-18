try:
    import googleapiclient
    from googleapiclient.discovery import build
    print("SUCCESS: googleapiclient is installed")
except ImportError as e:
    print(f"FAILURE: {e}")
