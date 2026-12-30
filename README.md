# Face recognition with Amazon Rekognition

A local Flask learning project with collection management, consent-based face enrollment and collection comparison using Amazon Rekognition. Results are possible matches, not proof of identity. Do not use this demo for surveillance, access control, employment decisions, or any high-stakes purpose.

## Run locally

Use Python 3.11 or 3.12. From this repository:

```sh
python -m venv .venv
# Windows PowerShell: .venv\Scripts\Activate.ps1
# macOS/Linux: source .venv/bin/activate
python -m pip install -r requirements.txt
python app.py
```

Open http://127.0.0.1:5002. The home page works without AWS; the cloud-backed pages require an authorized AWS account and region. Use the AWS SDK default credential chain (for example, an authorized AWS CLI profile with short-lived credentials). Set AWS_PROFILE and AWS_DEFAULT_REGION as appropriate. Do not download or store access keys in the repository. Optional FLASK_SECRET_KEY sets a stable local secret; otherwise an ephemeral one is generated.

Grant only the Rekognition actions needed by the demo: ListCollections, CreateCollection, DeleteCollection, DetectFaces, IndexFaces and SearchFacesByImage. Restrict collection-scoped permissions to your test resources where AWS supports it. AWS usage may incur charges.

## Privacy and limitations

- Use synthetic or explicitly consented images only; the application does not persist uploaded or preview images in public directories (the web framework may temporarily spool uploads).
- AWS processes requested images and face enrollment creates persistent biometric vectors in the selected collection. Obtain consent, limit retention, and delete test collections when finished.
- The demo is intentionally bound to localhost and does not implement multi-user authentication or authorization. Do not expose it on the public internet.
- This branch removes tracked uploaded/result images and the legacy credential CSV from the proposed current tree. Earlier commits may still contain them; review repository history and rotate any previously committed credentials. No history rewrite is performed.
- The 90% AWS similarity threshold is a demo setting, not a measured accuracy guarantee.

## Tests

```sh
python -m unittest discover -s tests -v
```

Tests use synthetic images and mocks; they do not contact AWS or use real faces.

## Structure

- app.py: local web server, routes, input validation and CSRF protection
- utils/: AWS client and service helpers
- templates/: responsive pages
- static/site.css: local styles
- tests/: automated validation
