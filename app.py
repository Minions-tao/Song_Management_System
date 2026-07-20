from flask import Flask, request, jsonify, send_from_directory
from flask_cors import CORS
from datetime import datetime
import os
import pymysql
from dotenv import load_dotenv
from contextlib import contextmanager

# 加载环境变量
load_dotenv()

# 初始化 Flask 应用
app = Flask(__name__, static_url_path='')
CORS(app)

# 数据库配置
DB_CONFIG = {
    'host': os.getenv('DB_HOST', 'localhost'),
    'user': os.getenv('DB_USER', 'root'),
    'password': os.getenv('DB_PASSWORD', 'QQq050620'),
    'database': os.getenv('DB_DATABASE', 'music_system'),
    'charset': 'utf8mb4',
    'cursorclass': pymysql.cursors.DictCursor
}

# 数据库连接管理
@contextmanager
def get_db_connection():
    """获取数据库连接的上下文管理器"""
    connection = None
    try:
        connection = pymysql.connect(**DB_CONFIG)
        yield connection
    except Exception as e:
        if connection:
            connection.rollback()
        raise e
    finally:
        if connection:
            connection.close()

# 根路由 - 返回主页
@app.route('/')
def index():
    return send_from_directory('static', 'index.html')

# 静态文件路由
@app.route('/<path:path>')
def serve_static(path):
    return send_from_directory('static', path)

# ===================================
# API路由 - 基础歌曲和歌手管理
# ===================================

# 获取所有歌曲（包含歌手信息）
@app.route('/api/songs', methods=['GET'])
def get_songs():
    try:
        with get_db_connection() as connection:
            with connection.cursor() as cursor:
                sql = """
                SELECT s.song_id, s.song_name, s.artist_id, a.artist_name, 
                       s.album, s.release_date, s.duration, s.genre
                FROM Song s 
                JOIN Artist a ON s.artist_id = a.artist_id
                ORDER BY s.song_id
                """
                cursor.execute(sql)
                songs = cursor.fetchall()
                
                # 格式化日期
                for song in songs:
                    if song['release_date']:
                        song['release_date'] = song['release_date'].strftime('%Y-%m-%d')
                
                return jsonify(songs)
    except Exception as e:
        return jsonify({'error': f'获取歌曲列表失败: {str(e)}'}), 500

# 添加歌曲
@app.route('/api/songs', methods=['POST'])
def add_song():
    try:
        data = request.json
        
        with get_db_connection() as connection:
            with connection.cursor() as cursor:
                # 检查歌手是否存在
                cursor.execute("SELECT artist_id FROM Artist WHERE artist_id = %s", (data['artist_id'],))
                if not cursor.fetchone():
                    return jsonify({'error': '歌手不存在'}), 400
                
                # 生成新的歌曲ID
                cursor.execute("SELECT song_id FROM Song ORDER BY song_id DESC LIMIT 1")
                last_song = cursor.fetchone()
                if last_song:
                    last_num = int(last_song['song_id'][1:])
                    new_song_id = f"S{last_num + 1:03d}"
                else:
                    new_song_id = "S001"
                
                # 插入歌曲
                sql = """
                INSERT INTO Song (song_id, song_name, artist_id, album, release_date, duration, genre)
                VALUES (%s, %s, %s, %s, %s, %s, %s)
                """
                
                release_date = datetime.strptime(data['release_date'], '%Y-%m-%d').date() if data.get('release_date') else None
                
                cursor.execute(sql, (
                    new_song_id,
                    data['song_name'],
                    data['artist_id'],
                    data.get('album'),
                    release_date,
                    data.get('duration'),
                    data.get('genre')
                ))
                
                connection.commit()
                return jsonify({'message': '歌曲添加成功', 'song_id': new_song_id}), 201
                
    except Exception as e:
        return jsonify({'error': f'添加歌曲失败: {str(e)}'}), 500

# 更新歌曲
@app.route('/api/songs/<song_id>', methods=['PUT'])
def update_song(song_id):
    try:
        data = request.json
        
        with get_db_connection() as connection:
            with connection.cursor() as cursor:
                # 检查歌曲是否存在
                cursor.execute("SELECT song_id FROM Song WHERE song_id = %s", (song_id,))
                if not cursor.fetchone():
                    return jsonify({'error': '歌曲不存在'}), 404
                
                # 检查歌手是否存在（如果要更新歌手）
                if 'artist_id' in data:
                    cursor.execute("SELECT artist_id FROM Artist WHERE artist_id = %s", (data['artist_id'],))
                    if not cursor.fetchone():
                        return jsonify({'error': '歌手不存在'}), 400
                
                # 构建更新语句
                update_fields = []
                values = []
                
                if 'song_name' in data:
                    update_fields.append("song_name = %s")
                    values.append(data['song_name'])
                
                if 'artist_id' in data:
                    update_fields.append("artist_id = %s")
                    values.append(data['artist_id'])
                
                if 'album' in data:
                    update_fields.append("album = %s")
                    values.append(data['album'])
                
                if 'release_date' in data:
                    update_fields.append("release_date = %s")
                    release_date = datetime.strptime(data['release_date'], '%Y-%m-%d').date() if data['release_date'] else None
                    values.append(release_date)
                
                if 'duration' in data:
                    update_fields.append("duration = %s")
                    values.append(data['duration'])
                
                if 'genre' in data:
                    update_fields.append("genre = %s")
                    values.append(data['genre'])
                
                if update_fields:
                    sql = f"UPDATE Song SET {', '.join(update_fields)} WHERE song_id = %s"
                    values.append(song_id)
                    cursor.execute(sql, values)
                    connection.commit()
                
                return jsonify({'message': '歌曲更新成功'})
                
    except Exception as e:
        return jsonify({'error': f'更新歌曲失败: {str(e)}'}), 500

# 删除歌曲（软删除）
@app.route('/api/songs/<song_id>', methods=['DELETE'])
def delete_song(song_id):
    try:
        with get_db_connection() as connection:
            with connection.cursor() as cursor:
                # 调用存储过程进行安全删除
                cursor.callproc('SafeDeleteSong', (song_id,))
                result = cursor.fetchone()
                
                connection.commit()
                
                if result and result.get('status') == 'success':
                    return jsonify({'message': result.get('message', '歌曲删除成功')})
                else:
                    return jsonify({'error': result.get('message', '删除失败')}), 400
                
    except Exception as e:
        return jsonify({'error': f'删除歌曲失败: {str(e)}'}), 500

# 获取所有歌手
@app.route('/api/artists', methods=['GET'])
def get_artists():
    try:
        with get_db_connection() as connection:
            with connection.cursor() as cursor:
                sql = """
                SELECT artist_id, artist_name, birth_date, nationality, 
                       gender, debut_year, description
                FROM Artist
                ORDER BY artist_id
                """
                cursor.execute(sql)
                artists = cursor.fetchall()
                
                # 格式化日期
                for artist in artists:
                    if artist['birth_date']:
                        artist['birth_date'] = artist['birth_date'].strftime('%Y-%m-%d')
                
                return jsonify(artists)
    except Exception as e:
        return jsonify({'error': f'获取歌手列表失败: {str(e)}'}), 500

# 添加歌手
@app.route('/api/artists', methods=['POST'])
def add_artist():
    try:
        data = request.json
        
        with get_db_connection() as connection:
            with connection.cursor() as cursor:
                # 生成新的歌手ID
                cursor.execute("SELECT artist_id FROM Artist ORDER BY artist_id DESC LIMIT 1")
                last_artist = cursor.fetchone()
                if last_artist:
                    last_num = int(last_artist['artist_id'][1:])
                    new_artist_id = f"A{last_num + 1:03d}"
                else:
                    new_artist_id = "A001"
                
                # 插入歌手
                sql = """
                INSERT INTO Artist (artist_id, artist_name, birth_date, nationality, gender, debut_year, description)
                VALUES (%s, %s, %s, %s, %s, %s, %s)
                """
                
                birth_date = datetime.strptime(data['birth_date'], '%Y-%m-%d').date() if data.get('birth_date') else None
                
                cursor.execute(sql, (
                    new_artist_id,
                    data['artist_name'],
                    birth_date,
                    data.get('nationality'),
                    data.get('gender', '男'),
                    data.get('debut_year'),
                    data.get('description')
                ))
                
                connection.commit()
                return jsonify({
                    'message': '歌手添加成功',
                    'artist_id': new_artist_id
                }), 201
                
    except Exception as e:
        return jsonify({'error': f'添加歌手失败: {str(e)}'}), 500

# 高级搜索歌曲
@app.route('/api/songs/advanced-search', methods=['GET'])
def advanced_search_songs():
    try:
        # 获取搜索参数
        keyword = request.args.get('keyword', '').strip()
        genre = request.args.get('genre', '').strip()
        year_from = request.args.get('year_from', type=int)
        year_to = request.args.get('year_to', type=int)
        limit = request.args.get('limit', type=int)
        
        with get_db_connection() as connection:
            with connection.cursor() as cursor:
                # 使用存储过程进行高级搜索
                cursor.callproc('SearchSongs', (keyword, genre, year_from, year_to, limit))
                songs = cursor.fetchall()
                
                # 格式化日期
                for song in songs:
                    if song['release_date']:
                        song['release_date'] = song['release_date'].strftime('%Y-%m-%d')
                
                # 构建搜索参数对象
                search_params = {}
                if keyword:
                    search_params['keyword'] = keyword
                if genre:
                    search_params['genre'] = genre
                if year_from:
                    search_params['year_from'] = year_from
                if year_to:
                    search_params['year_to'] = year_to
                
                return jsonify({
                    'songs': songs,
                    'count': len(songs),
                    'search_params': search_params
                })
                
    except Exception as e:
        return jsonify({'error': f'高级搜索失败: {str(e)}'}), 500

# ===================================
# 专项查询功能
# ===================================

# 获取可用查询类型
@app.route('/api/query/types', methods=['GET'])
def get_query_types():
    """获取所有可用的查询类型"""
    query_types = [
        {
            'id': 'artists-by-album',
            'name': '按专辑查询歌手',
            'description': '查询发布指定专辑的歌手信息',
            'params': [{'name': 'album', 'type': 'string', 'description': '专辑名称'}]
        },
        {
            'id': 'songs-by-playlist',
            'name': '按歌单查询歌曲',
            'description': '查询指定歌单中的所有歌曲',
            'params': [{'name': 'playlist_name', 'type': 'string', 'description': '歌单名称'}]
        },
        {
            'id': 'artists-after-year',
            'name': '按出生日期查询歌手',
            'description': '查询指定年份后出生的歌手',
            'params': [{'name': 'year', 'type': 'integer', 'description': '年份'}]
        },
        {
            'id': 'songs-by-genre',
            'name': '按风格查询歌曲',
            'description': '查询指定音乐风格的所有歌曲',
            'params': [{'name': 'genre', 'type': 'string', 'description': '音乐风格'}]
        },
        {
            'id': 'high-play-artists',
            'name': '按热度查询歌手',
            'description': '查询高收藏量歌手（默认100万+）',
            'params': [{'name': 'min_plays', 'type': 'integer', 'description': '最低收藏量（可选）'}]
        },
        {
            'id': 'top-songs-artists',
            'name': '按播放量查询热门歌曲',
            'description': '查询播放量排行榜前N名的歌曲',
            'params': [
                {'name': 'limit', 'type': 'integer', 'description': '返回数量（默认3）'},
                {'name': 'offset', 'type': 'integer', 'description': '偏移量（默认0）'}
            ]
        },

        {
            'id': 'high-play-artists-in-playlist',
            'name': '查询歌单中高热度歌手',
            'description': '在指定歌单中查询最高热度大于指定值的歌手（基于收藏量）',
            'params': [
                {'name': 'playlist_name', 'type': 'string', 'description': '歌单名称（支持模糊匹配）'},
                {'name': 'min_heat_count', 'type': 'integer', 'description': '最低热度值（默认3000000）'}
            ]
        }
    ]
    return jsonify({'query_types': query_types})

# 按专辑查询歌手
@app.route('/api/query/artists-by-album', methods=['GET'])
def query_artists_by_album():
    try:
        album = request.args.get('album', '').strip()
        if not album:
            return jsonify({'error': '专辑名称不能为空'}), 400
        
        with get_db_connection() as connection:
            with connection.cursor() as cursor:
                sql = """
                SELECT DISTINCT a.artist_name, a.birth_date, a.description, a.nationality, a.debut_year, s.album
                FROM Song s
                INNER JOIN Artist a ON s.artist_id = a.artist_id
                WHERE s.album LIKE %s
                ORDER BY a.artist_name
                """
                cursor.execute(sql, (f'%{album}%',))
                artists = cursor.fetchall()
                
                # 格式化日期
                for artist in artists:
                    if artist['birth_date']:
                        artist['birth_date'] = artist['birth_date'].strftime('%Y-%m-%d')
                
                return jsonify({
                    'album': album,
                    'artists': artists,
                    'count': len(artists)
                })
    except Exception as e:
        return jsonify({'error': f'查询失败: {str(e)}'}), 500

# 按歌单查询歌曲
@app.route('/api/query/songs-by-playlist', methods=['GET'])
def query_songs_by_playlist():
    try:
        playlist_name = request.args.get('playlist_name', '').strip()
        if not playlist_name:
            return jsonify({'error': '歌单名称不能为空'}), 400
        
        with get_db_connection() as connection:
            with connection.cursor() as cursor:
                sql = """
                SELECT p.playlist_id, p.playlist_name, s.song_name, a.artist_name, s.album, s.play_count
                FROM Playlist p
                INNER JOIN PlaylistSong ps ON p.playlist_id = ps.playlist_id
                INNER JOIN Song s ON ps.song_id = s.song_id
                INNER JOIN Artist a ON s.artist_id = a.artist_id
                WHERE p.playlist_name LIKE %s
                ORDER BY s.song_name
                """
                cursor.execute(sql, (f'%{playlist_name}%',))
                songs = cursor.fetchall()
                
                return jsonify({
                    'playlist_name': playlist_name,
                    'songs': songs,
                    'count': len(songs)
                })
    except Exception as e:
        return jsonify({'error': f'查询失败: {str(e)}'}), 500

# 按出生年份查询歌手
@app.route('/api/query/artists-after-year', methods=['GET'])
def query_artists_after_year():
    try:
        year = request.args.get('year', '').strip()
        if not year:
            return jsonify({'error': '年份不能为空'}), 400
        
        try:
            year = int(year)
        except ValueError:
            return jsonify({'error': '年份格式不正确'}), 400
        
        with get_db_connection() as connection:
            with connection.cursor() as cursor:
                sql = """
                SELECT a.artist_name, a.birth_date, a.nationality, a.debut_year
                FROM Artist a
                WHERE a.artist_id NOT IN (
                    SELECT artist_id FROM Artist 
                    WHERE birth_date IS NULL OR YEAR(birth_date) <= %s
                )
                ORDER BY a.birth_date DESC
                """
                cursor.execute(sql, (year,))
                artists = cursor.fetchall()
                
                # 格式化日期
                for artist in artists:
                    if artist['birth_date']:
                        artist['birth_date'] = artist['birth_date'].strftime('%Y-%m-%d')
                
                return jsonify({
                    'year': year,
                    'artists': artists,
                    'count': len(artists)
                })
    except Exception as e:
        return jsonify({'error': f'查询失败: {str(e)}'}), 500

# 按风格查询歌曲
@app.route('/api/query/songs-by-genre', methods=['GET'])
def query_songs_by_genre():
    try:
        genre = request.args.get('genre', '').strip()
        if not genre:
            return jsonify({'error': '音乐风格不能为空'}), 400
        
        with get_db_connection() as connection:
            with connection.cursor() as cursor:
                sql = """
                SELECT s.song_name, a.artist_name, s.album, s.release_date, s.play_count
                FROM Song s
                INNER JOIN Artist a ON s.artist_id = a.artist_id
                WHERE EXISTS (
                    SELECT 1 FROM Song s2 
                    WHERE s2.genre = %s AND s.genre = s2.genre
                )
                ORDER BY s.play_count DESC, s.song_name
                """
                cursor.execute(sql, (genre,))
                songs = cursor.fetchall()
                
                # 格式化日期
                for song in songs:
                    if song['release_date']:
                        song['release_date'] = song['release_date'].strftime('%Y-%m-%d')
                
                return jsonify({
                    'genre': genre,
                    'songs': songs,
                    'count': len(songs)
                })
    except Exception as e:
        return jsonify({'error': f'查询失败: {str(e)}'}), 500

# 查询高收藏量歌手
@app.route('/api/query/high-play-artists', methods=['GET'])
def query_high_play_artists():
    try:
        min_favorites = request.args.get('min_plays', '1000000')
        try:
            min_favorites = int(min_favorites)
        except ValueError:
            min_favorites = 1000000
        
        with get_db_connection() as connection:
            with connection.cursor() as cursor:
                sql = """
                SELECT a.artist_name, 
                       MAX(s.favorite_count) as max_favorite_count,
                       COUNT(s.song_id) as total_songs,
                       AVG(s.favorite_count) as avg_favorite_count
                FROM Artist a
                INNER JOIN Song s ON a.artist_id = s.artist_id
                GROUP BY a.artist_id, a.artist_name
                HAVING MAX(s.favorite_count) >= %s
                ORDER BY max_favorite_count DESC
                """
                cursor.execute(sql, (min_favorites,))
                artists = cursor.fetchall()
                
                # 格式化数据
                for artist in artists:
                    if artist['avg_favorite_count']:
                        artist['avg_favorite_count'] = round(float(artist['avg_favorite_count']), 2)
                
                return jsonify({
                    'min_favorites': min_favorites,
                    'artists': artists,
                    'count': len(artists)
                })
    except Exception as e:
        return jsonify({'error': f'查询失败: {str(e)}'}), 500

# 查询播放量前三名歌曲
@app.route('/api/query/top-songs-artists', methods=['GET'])
def query_top_songs_artists():
    try:
        limit = request.args.get('limit', '3')
        offset = request.args.get('offset', '0')
        
        try:
            limit = int(limit)
            offset = int(offset)
        except ValueError:
            limit = 3
            offset = 0
        
        with get_db_connection() as connection:
            with connection.cursor() as cursor:
                sql = """
                SELECT s.song_name, a.artist_name, s.play_count, s.album, s.genre
                FROM Song s
                INNER JOIN Artist a ON s.artist_id = a.artist_id
                ORDER BY s.play_count DESC
                LIMIT %s OFFSET %s
                """
                cursor.execute(sql, (limit, offset))
                top_songs = cursor.fetchall()
                
                return jsonify({
                    'top_songs': top_songs,
                    'limit': limit,
                    'offset': offset,
                    'count': len(top_songs)
                })
    except Exception as e:
        return jsonify({'error': f'查询失败: {str(e)}'}), 500



# 查询歌单中高热度歌手
@app.route('/api/query/high-play-artists-in-playlist', methods=['GET'])
def query_high_play_artists_in_playlist():
    try:
        playlist_name = request.args.get('playlist_name', '').strip()
        min_play_count = request.args.get('min_heat_count', '3')  # 保持参数名兼容性，设置合理的默认值
        
        if not playlist_name:
            return jsonify({'error': '歌单名称不能为空'}), 400
        
        try:
            min_play_count = int(min_play_count)
        except ValueError:
            min_play_count = 3
        
        with get_db_connection() as connection:
            with connection.cursor() as cursor:
                cursor.execute("""
                    SELECT DISTINCT
                        pdv.artist_name,
                        MAX(pdv.play_count) as max_play_count,
                        COUNT(pdv.song_id) as total_songs,
                        AVG(pdv.play_count) as avg_play_count,
                        pdv.playlist_name,
                        pdv.playlist_id
                    FROM PlaylistDetailView pdv
                    WHERE pdv.playlist_name LIKE %s
                    GROUP BY pdv.artist_name, pdv.playlist_name, pdv.playlist_id
                    HAVING MAX(pdv.play_count) > %s
                    ORDER BY max_play_count DESC
                """, (f'%{playlist_name}%', min_play_count))
                results = cursor.fetchall()
                
                # 格式化平均播放量数据
                for artist in results:
                    if artist['avg_play_count']:
                        artist['avg_play_count'] = round(float(artist['avg_play_count']), 2)
                
                if not results:
                    return jsonify({'error': f'在歌单 "{playlist_name}" 中未找到播放量大于 {min_play_count:,} 的歌手'}), 404
                
                return jsonify({
                    'playlist_name': playlist_name,
                    'min_play_count': min_play_count,
                    'artists': results,
                    'count': len(results)
                })
                
    except Exception as e:
        return jsonify({'error': f'查询失败: {str(e)}'}), 500

# ===================================
# 数据更新功能
# ===================================

# 获取数据更新操作类型
@app.route('/api/update/types', methods=['GET'])
def get_update_types():
    """获取所有可用的数据更新操作类型"""
    update_types = [
        {
            'id': 'add-artist',
            'name': '添加歌手',
            'description': '添加新歌手到系统中，歌手ID将自动生成',
            'method': 'POST',
            'params': [
                {'name': 'artist_name', 'type': 'string', 'description': '歌手名称', 'required': True},
                {'name': 'birth_date', 'type': 'date', 'description': '出生日期'},
                {'name': 'nationality', 'type': 'string', 'description': '国籍'},
                {'name': 'gender', 'type': 'string', 'description': '性别'},
                {'name': 'debut_year', 'type': 'number', 'description': '出道年份'},
                {'name': 'description', 'type': 'string', 'description': '个人简介'},

            ]
        },
        {
            'id': 'remove-song-from-playlist',
            'name': '从歌单删除歌曲',
            'description': '从指定歌单中删除指定名称的歌曲',
            'method': 'DELETE',
            'params': [
                {'name': 'playlist_id', 'type': 'string', 'description': '歌单ID'},
                {'name': 'song_name', 'type': 'string', 'description': '歌曲名称'}
            ]
        },
        {
            'id': 'add-song-to-playlist',
            'name': '向歌单添加歌曲',
            'description': '向指定歌单中添加指定名称的歌曲',
            'method': 'POST',
            'params': [
                {'name': 'playlist_id', 'type': 'string', 'description': '歌单ID'},
                {'name': 'song_name', 'type': 'string', 'description': '歌曲名称'}
            ]
        },
        {
            'id': 'delete-artist',
            'name': '删除歌手',
            'description': '通过歌手名称删除指定歌手（级联删除所有歌曲及相关数据）',
            'method': 'DELETE',
            'params': [
                {'name': 'artist_name', 'type': 'string', 'description': '歌手名称'},
                {'name': 'artist_id', 'type': 'string', 'description': '歌手ID（当有重名时需要）'}
            ]
        }
    ]
    return jsonify({'update_types': update_types})

# 从歌单删除歌曲
@app.route('/api/update/remove-song-from-playlist', methods=['DELETE'])
def remove_song_from_playlist():
    try:
        data = request.json
        playlist_id = data.get('playlist_id', '').strip()
        song_name = data.get('song_name', '').strip()
        
        if not playlist_id or not song_name:
            return jsonify({'error': '歌单ID和歌曲名称不能为空'}), 400
        
        with get_db_connection() as connection:
            with connection.cursor() as cursor:
                # 检查歌单是否存在
                cursor.execute("SELECT playlist_name FROM Playlist WHERE playlist_id = %s", (playlist_id,))
                playlist = cursor.fetchone()
                if not playlist:
                    return jsonify({'error': '歌单不存在'}), 404
                
                # 删除歌曲
                delete_sql = """
                DELETE FROM PlaylistSong 
                WHERE playlist_id = %s 
                AND song_id IN (
                    SELECT s.song_id 
                    FROM Song s 
                    WHERE s.song_name = %s
                )
                """
                
                cursor.execute(delete_sql, (playlist_id, song_name))
                affected_rows = cursor.rowcount
                
                if affected_rows > 0:
                    connection.commit()
                    return jsonify({
                        'success': True,
                        'message': f'成功从歌单 "{playlist["playlist_name"]}" 中删除了 {affected_rows} 首名为 "{song_name}" 的歌曲',
                        'affected_rows': affected_rows
                    })
                else:
                    return jsonify({'error': f'在歌单中未找到名为 "{song_name}" 的歌曲'}), 404
                    
    except Exception as e:
        return jsonify({'error': f'删除失败: {str(e)}'}), 500

# 向歌单添加歌曲
@app.route('/api/update/add-song-to-playlist', methods=['POST'])
def add_song_to_playlist():
    try:
        data = request.json
        playlist_id = data.get('playlist_id', '').strip()
        song_name = data.get('song_name', '').strip()
        
        if not playlist_id or not song_name:
            return jsonify({'error': '歌单ID和歌曲名称不能为空'}), 400
        
        with get_db_connection() as connection:
            with connection.cursor() as cursor:
                # 检查歌单是否存在
                cursor.execute("SELECT playlist_name FROM Playlist WHERE playlist_id = %s", (playlist_id,))
                playlist = cursor.fetchone()
                if not playlist:
                    return jsonify({'error': '歌单不存在'}), 404
                
                # 添加歌曲
                insert_sql = """
                INSERT IGNORE INTO PlaylistSong (playlist_id, song_id)
                SELECT %s, s.song_id
                FROM Song s 
                WHERE s.song_name = %s
                AND s.song_id NOT IN (
                    SELECT song_id FROM PlaylistSong WHERE playlist_id = %s
                )
                """
                
                cursor.execute(insert_sql, (playlist_id, song_name, playlist_id))
                affected_rows = cursor.rowcount
                
                if affected_rows > 0:
                    connection.commit()
                    return jsonify({
                        'success': True,
                        'message': f'成功向歌单 "{playlist["playlist_name"]}" 中添加了 {affected_rows} 首名为 "{song_name}" 的歌曲',
                        'affected_rows': affected_rows
                    })
                else:
                    return jsonify({'error': f'歌曲 "{song_name}" 已存在于歌单中，或添加失败'}), 400
                    
    except Exception as e:
        return jsonify({'error': f'添加失败: {str(e)}'}), 500

# 删除指定歌手
@app.route('/api/update/delete-artist', methods=['DELETE'])
def delete_artist():
    try:
        data = request.json
        artist_name = data.get('artist_name', '').strip()
        artist_id = data.get('artist_id', '').strip()
        
        if not artist_name and not artist_id:
            return jsonify({'error': '歌手名称或歌手ID不能都为空'}), 400
        
        with get_db_connection() as connection:
            with connection.cursor() as cursor:
                # 构建查询条件
                if artist_id:
                    where_clause = "artist_id = %s"
                    param = artist_id
                else:
                    where_clause = "artist_name = %s"
                    param = artist_name
                
                # 检查歌手是否存在
                cursor.execute(f"SELECT artist_id, artist_name FROM Artist WHERE {where_clause}", (param,))
                artists = cursor.fetchall()
                
                if not artists:
                    return jsonify({'error': '未找到匹配的歌手'}), 404
                
                if len(artists) > 1 and not artist_id:
                    return jsonify({
                        'error': '存在多个同名歌手，请选择要删除的具体歌手',
                        'artists': artists
                    }), 400
                
                # 获取要删除的歌手信息
                target_artist = artists[0]
                target_artist_id = target_artist['artist_id']
                target_artist_name = target_artist['artist_name']
                
                # 统计相关数据
                cursor.execute("SELECT COUNT(*) as song_count FROM Song WHERE artist_id = %s", (target_artist_id,))
                song_count = cursor.fetchone()['song_count']
                
                cursor.execute("""
                    SELECT COUNT(*) as playlist_count
                    FROM PlaylistSong ps
                    JOIN Song s ON ps.song_id = s.song_id
                    WHERE s.artist_id = %s
                """, (target_artist_id,))
                playlist_count = cursor.fetchone()['playlist_count']
                
                # 删除歌手（触发级联删除）
                cursor.execute("DELETE FROM Artist WHERE artist_id = %s", (target_artist_id,))
                
                if cursor.rowcount > 0:
                    connection.commit()
                    return jsonify({
                        'success': True,
                        'message': f'成功级联删除歌手 "{target_artist_name}" (ID: {target_artist_id}) 及其所有相关数据',
                        'details': {
                            'artist_id': target_artist_id,
                            'artist_name': target_artist_name,
                            'songs_deleted': song_count,
                            'playlists_affected': playlist_count
                        }
                    })
                else:
                    return jsonify({'error': '删除失败，歌手可能不存在'}), 400
                    
    except Exception as e:
        return jsonify({'error': f'删除失败: {str(e)}'}), 500

# ===================================
# 歌单管理
# ===================================

# 获取所有歌单
@app.route('/api/playlists', methods=['GET'])
def get_playlists():
    try:
        with get_db_connection() as connection:
            with connection.cursor() as cursor:
                sql = """
                SELECT playlist_id, playlist_name, song_count
                FROM Playlist
                ORDER BY playlist_id
                """
                cursor.execute(sql)
                playlists = cursor.fetchall()
                
                return jsonify(playlists)
    except Exception as e:
        return jsonify({'error': f'获取歌单失败: {str(e)}'}), 500

# 创建歌单
@app.route('/api/playlists', methods=['POST'])
def create_playlist():
    try:
        data = request.json
        playlist_name = data.get('playlist_name', '').strip()
        
        if not playlist_name:
            return jsonify({'error': '歌单名称不能为空'}), 400
        
        # 检查歌单名称长度
        if len(playlist_name) > 100:
            return jsonify({'error': '歌单名称不能超过100个字符'}), 400
        
        with get_db_connection() as connection:
            with connection.cursor() as cursor:
                # 检查歌单名称是否已存在
                cursor.execute("SELECT playlist_id FROM Playlist WHERE playlist_name = %s", (playlist_name,))
                if cursor.fetchone():
                    return jsonify({'error': '歌单名称已存在'}), 400
                
                # 生成新的歌单ID
                cursor.execute("SELECT playlist_id FROM Playlist ORDER BY playlist_id DESC LIMIT 1")
                last_playlist = cursor.fetchone()
                if last_playlist:
                    last_num = int(last_playlist['playlist_id'][1:])
                    new_playlist_id = f"P{last_num + 1:03d}"
                else:
                    new_playlist_id = "P001"
                
                # 插入歌单
                sql = """
                INSERT INTO Playlist (playlist_id, playlist_name)
                VALUES (%s, %s)
                """
                cursor.execute(sql, (new_playlist_id, playlist_name))
                
                connection.commit()
                return jsonify({
                    'message': '歌单创建成功',
                    'playlist_id': new_playlist_id,
                    'playlist_name': playlist_name
                }), 201
                
    except Exception as e:
        return jsonify({'error': f'创建歌单失败: {str(e)}'}), 500

# ===================================
# 搜索歌手功能（用于删除歌手时的搜索）
# ===================================

@app.route('/api/artists/search-by-name', methods=['POST'])
def search_artists_by_name():
    try:
        data = request.json
        artist_name = data.get('artist_name', '').strip()
        if not artist_name:
            return jsonify({'success': False, 'error': '歌手名称不能为空'}), 400
        
        with get_db_connection() as connection:
            with connection.cursor() as cursor:
                sql = """
                SELECT a.artist_id, a.artist_name, a.birth_date, a.gender, a.nationality, a.debut_year, 
                       a.description, COUNT(s.song_id) as song_count
                FROM Artist a
                LEFT JOIN Song s ON a.artist_id = s.artist_id
                WHERE a.artist_name LIKE %s
                GROUP BY a.artist_id, a.artist_name, a.birth_date, a.gender, a.nationality, a.debut_year, a.description
                ORDER BY a.artist_name
                """
                cursor.execute(sql, (f'%{artist_name}%',))
                artists = cursor.fetchall()
                
                # 格式化日期
                for artist in artists:
                    if artist['birth_date']:
                        artist['birth_date'] = artist['birth_date'].strftime('%Y-%m-%d')
                
                if artists:
                    return jsonify({
                        'success': True,
                        'data': artists,
                        'message': f'找到 {len(artists)} 个匹配的歌手'
                    })
                else:
                    return jsonify({
                        'success': False,
                        'data': [],
                        'message': '未找到匹配的歌手'
                    })
                
    except Exception as e:
        return jsonify({'success': False, 'error': f'搜索歌手失败: {str(e)}'}), 500

# ===================================
# 播放顺序管理 API
# ===================================

# 获取所有播放会话
@app.route('/api/play-sessions', methods=['GET'])
def get_play_sessions():
    try:
        with get_db_connection() as connection:
            with connection.cursor() as cursor:
                cursor.callproc('GetAllPlaySessions')
                sessions = cursor.fetchall()
                
                # 格式化时间
                for session in sessions:
                    if session.get('session_start'):
                        session['session_start'] = session['session_start'].strftime('%Y-%m-%d %H:%M:%S')
                    if session.get('session_end'):
                        session['session_end'] = session['session_end'].strftime('%Y-%m-%d %H:%M:%S')
                
                return jsonify(sessions)
    except Exception as e:
        return jsonify({'error': f'获取播放会话失败: {str(e)}'}), 500

# 创建播放会话
@app.route('/api/play-sessions', methods=['POST'])
def create_play_session():
    try:
        data = request.json
        playlist_id = data.get('playlist_id', '').strip()
        session_name = data.get('session_name', '').strip()
        
        if not playlist_id:
            return jsonify({'error': '歌单ID不能为空'}), 400
        
        if not session_name:
            return jsonify({'error': '播放会话名称不能为空'}), 400
        
        # 生成会话ID
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        session_id = f"SESSION_{timestamp}_{session_name}"
        
        with get_db_connection() as connection:
            with connection.cursor() as cursor:
                # 检查歌单是否存在
                cursor.execute("SELECT playlist_name FROM Playlist WHERE playlist_id = %s", (playlist_id,))
                playlist = cursor.fetchone()
                if not playlist:
                    return jsonify({'error': '歌单不存在'}), 404
                
                # 调用存储过程创建播放会话
                cursor.callproc('CreatePlaySession', (session_id, playlist_id))
                result = cursor.fetchone()
                
                if result and result.get('status') == 'success':
                    connection.commit()
                    return jsonify({
                        'success': True,
                        'message': result.get('message'),
                        'session_id': session_id,
                        'playlist_name': playlist['playlist_name'],
                        'song_count': result.get('song_count', 0)
                    }), 201
                else:
                    return jsonify({'error': result.get('message', '创建播放会话失败')}), 400
                
    except Exception as e:
        return jsonify({'error': f'创建播放会话失败: {str(e)}'}), 500

# 获取播放会话的递归播放列表
@app.route('/api/play-sessions/<session_id>/recursive', methods=['GET'])
def get_playlist_recursive(session_id):
    try:
        with get_db_connection() as connection:
            with connection.cursor() as cursor:
                cursor.callproc('GetPlaylistRecursive', (session_id,))
                playlist = cursor.fetchall()
                
                return jsonify({
                    'session_id': session_id,
                    'playlist': playlist,
                    'total_songs': len(playlist)
                })
                
    except Exception as e:
        return jsonify({'error': f'获取递归播放列表失败: {str(e)}'}), 500

# 获取播放会话详情
@app.route('/api/play-sessions/<session_id>/details', methods=['GET'])
def get_play_session_details(session_id):
    try:
        with get_db_connection() as connection:
            with connection.cursor() as cursor:
                cursor.callproc('GetPlaylistBySession', (session_id,))
                details = cursor.fetchall()
                
                # 格式化时间
                for detail in details:
                    if detail.get('created_at'):
                        detail['created_at'] = detail['created_at'].strftime('%Y-%m-%d %H:%M:%S')
                
                return jsonify({
                    'session_id': session_id,
                    'details': details,
                    'total_songs': len(details)
                })
                
    except Exception as e:
        return jsonify({'error': f'获取播放会话详情失败: {str(e)}'}), 500



if __name__ == '__main__':
    app.run(host='0.0.0.0', port=8080, debug=True) 