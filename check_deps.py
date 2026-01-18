try:
    import google_auth_oauthlib
    print("SUCCESS: google_auth_oauthlib is installed")
except ImportError as e:
    print(f"FAILURE: {e}")
