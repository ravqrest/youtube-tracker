from flask import Flask, render_template, jsonify, request
import requests
import os
import time
from datetime import datetime

app = Flask(__name__)

# YouTube Data API key - bunu kendi anahtarınla değiştir
API_KEY = os.environ.get('YOUTUBE_API_KEY', 'YOUR_API_KEY_HERE')
BASE_URL = 'https://www.googleapis.com/youtube/v3'

# Takip edilen kanalların geçmiş verilerini bellekte tut
channel_history = {}  # {channel_id: [{"time": ..., "subs": ..., "views": ...}, ...]}

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/api/search')
def search_channels():
    """Kanal ara"""
    query = request.args.get('q', '')
    if not query:
        return jsonify({'error': 'Arama terimi gerekli'}), 400
    
    try:
        resp = requests.get(f'{BASE_URL}/search', params={
            'part': 'snippet',
            'q': query,
            'type': 'channel',
            'maxResults': 5,
            'key': API_KEY
        })
        data = resp.json()
        
        if 'error' in data:
            return jsonify({'error': data['error']['message']}), 400
        
        channels = []
        for item in data.get('items', []):
            channels.append({
                'id': item['snippet']['channelId'],
                'title': item['snippet']['title'],
                'thumbnail': item['snippet']['thumbnails']['default']['url'],
                'description': item['snippet']['description'][:100]
            })
        
        return jsonify({'channels': channels})
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/stats')
def get_stats():
    """Kanal istatistiklerini getir"""
    channel_ids = request.args.get('ids', '')
    if not channel_ids:
        return jsonify({'error': 'Kanal ID gerekli'}), 400
    
    try:
        resp = requests.get(f'{BASE_URL}/channels', params={
            'part': 'statistics,snippet',
            'id': channel_ids,
            'key': API_KEY
        })
        data = resp.json()
        
        if 'error' in data:
            return jsonify({'error': data['error']['message']}), 400
        
        channels = []
        now = datetime.now().strftime('%H:%M:%S')
        
        for item in data.get('items', []):
            ch_id = item['id']
            stats = item['statistics']
            subs = int(stats.get('subscriberCount', 0))
            views = int(stats.get('viewCount', 0))
            
            # Geçmişe ekle
            if ch_id not in channel_history:
                channel_history[ch_id] = []
            
            channel_history[ch_id].append({
                'time': now,
                'subs': subs,
                'views': views
            })
            
            # Son 50 kayıt tut
            if len(channel_history[ch_id]) > 50:
                channel_history[ch_id] = channel_history[ch_id][-50:]
            
            channels.append({
                'id': ch_id,
                'title': item['snippet']['title'],
                'thumbnail': item['snippet']['thumbnails']['default']['url'],
                'subscriberCount': subs,
                'viewCount': views,
                'videoCount': int(stats.get('videoCount', 0)),
                'history': channel_history[ch_id]
            })
        
        return jsonify({'channels': channels})
    except Exception as e:
        return jsonify({'error': str(e)}), 500

if __name__ == '__main__':
    print("\n========================================")
    print("  YouTube Kanal Takip Uygulamasi")
    print("  http://localhost:5000")
    print("========================================\n")
    app.run(debug=True, host='0.0.0.0', port=5000)
