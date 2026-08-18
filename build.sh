#!/bin/bash
set -e

cd frontend
npm install
npm install react-router-dom
npm run build
cd ..

mkdir -p backend/frontend
cp -r frontend/build/* backend/frontend/build/

pip install -r backend/requirements-deploy.txt
