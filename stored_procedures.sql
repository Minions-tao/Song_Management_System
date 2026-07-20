-- ============================================
-- 歌曲管理系统存储过程集合
-- 创建日期: 2024-01-01
-- 描述: 包含所有数据库操作的存储过程、视图和触发器
-- ============================================

USE music_system;

-- ===========================================
-- 视图定义：为每个歌单创建视图
-- ===========================================

-- 删除现有的歌单视图
DROP VIEW IF EXISTS PlaylistView;
DROP VIEW IF EXISTS PlaylistDetailView;

-- 创建歌单详细视图（包含歌名、歌手、专辑、播放量、收藏量）
CREATE VIEW PlaylistDetailView AS
SELECT 
    p.playlist_id,
    p.playlist_name,
    s.song_id,
    s.song_name,
    a.artist_name,
    s.album,
    s.play_count,
    s.favorite_count
FROM Playlist p
JOIN PlaylistSong ps ON p.playlist_id = ps.playlist_id
JOIN Song s ON ps.song_id = s.song_id
JOIN Artist a ON s.artist_id = a.artist_id
ORDER BY p.playlist_id;

-- 创建歌单统计视图
CREATE VIEW PlaylistView AS
SELECT 
    p.playlist_id,
    p.playlist_name,
    p.song_count,
    COALESCE(MAX(s.play_count), 0) as max_play_count,
    COALESCE(AVG(s.play_count), 0) as avg_play_count,
    COALESCE(SUM(s.favorite_count), 0) as total_favorites
FROM Playlist p
LEFT JOIN PlaylistSong ps ON p.playlist_id = ps.playlist_id
LEFT JOIN Song s ON ps.song_id = s.song_id
WHERE s.song_id IS NULL OR s.song_id IS NOT NULL
GROUP BY p.playlist_id, p.playlist_name, p.song_count
ORDER BY p.playlist_id;

-- 删除现有的存储过程
DROP PROCEDURE IF EXISTS SafeDeleteSong;
DROP PROCEDURE IF EXISTS SearchSongs;

-- ===================================
-- 1. 安全删除歌曲（软删除）
-- ===================================
DELIMITER //
CREATE PROCEDURE SafeDeleteSong(IN p_song_id VARCHAR(20))
BEGIN
    DECLARE song_exists INT DEFAULT 0;
    
    -- 检查歌曲是否存在
    SELECT COUNT(*) INTO song_exists FROM Song WHERE song_id = p_song_id;
    
    IF song_exists > 0 THEN
        -- 从歌单中移除该歌曲
        DELETE FROM PlaylistSong WHERE song_id = p_song_id;
        
        -- 删除歌曲
        DELETE FROM Song WHERE song_id = p_song_id;
        
        SELECT 'success' as status, CONCAT('歌曲 ', p_song_id, ' 已删除') as message;
    ELSE
        SELECT 'error' as status, '歌曲不存在或已删除' as message;
    END IF;
END //
DELIMITER ;

-- ===================================
-- 2. 高级搜索歌曲
-- ===================================
DELIMITER //
CREATE PROCEDURE SearchSongs(
    IN p_keyword VARCHAR(100),
    IN p_genre VARCHAR(50),
    IN p_year_from INT,
    IN p_year_to INT,
    IN p_limit INT
)
BEGIN
    DECLARE sql_query TEXT;
    
    SET sql_query = 'SELECT s.song_id, s.song_name, a.artist_name, s.album, s.release_date, s.duration, s.genre, s.play_count, s.favorite_count 
                     FROM Song s 
                     JOIN Artist a ON s.artist_id = a.artist_id 
                     WHERE 1=1';
    
    -- 添加关键词搜索条件
    IF p_keyword IS NOT NULL AND TRIM(p_keyword) != '' THEN
        SET sql_query = CONCAT(sql_query, ' AND (s.song_name LIKE ''%', p_keyword, '%'' OR a.artist_name LIKE ''%', p_keyword, '%'' OR s.album LIKE ''%', p_keyword, '%'')');
    END IF;
    
    -- 添加类型搜索条件
    IF p_genre IS NOT NULL AND TRIM(p_genre) != '' THEN
        SET sql_query = CONCAT(sql_query, ' AND s.genre = ''', p_genre, '''');
    END IF;
    
    -- 添加年份范围条件
    IF p_year_from IS NOT NULL THEN
        SET sql_query = CONCAT(sql_query, ' AND YEAR(s.release_date) >= ', p_year_from);
    END IF;
    
    IF p_year_to IS NOT NULL THEN
        SET sql_query = CONCAT(sql_query, ' AND YEAR(s.release_date) <= ', p_year_to);
    END IF;
    
    -- 排序和限制
    SET sql_query = CONCAT(sql_query, ' ORDER BY s.play_count DESC, s.song_name');
    
    IF p_limit IS NOT NULL AND p_limit > 0 THEN
        SET sql_query = CONCAT(sql_query, ' LIMIT ', p_limit);
    END IF;
    
    SET @sql = sql_query;
    PREPARE stmt FROM @sql;
    EXECUTE stmt;
    DEALLOCATE PREPARE stmt;
END //
DELIMITER ;

-- ===================================
-- 触发器：自动更新歌单歌曲数量
-- ===================================
DELIMITER //
CREATE TRIGGER UpdatePlaylistSongCount
AFTER INSERT ON PlaylistSong
FOR EACH ROW
BEGIN
    UPDATE Playlist 
    SET song_count = (
        SELECT COUNT(*) 
        FROM PlaylistSong 
        WHERE playlist_id = NEW.playlist_id
    )
    WHERE playlist_id = NEW.playlist_id;
END //
DELIMITER ;

DELIMITER //
CREATE TRIGGER UpdatePlaylistSongCountDelete
AFTER DELETE ON PlaylistSong
FOR EACH ROW
BEGIN
    UPDATE Playlist 
    SET song_count = (
        SELECT COUNT(*) 
        FROM PlaylistSong 
        WHERE playlist_id = OLD.playlist_id
    )
    WHERE playlist_id = OLD.playlist_id;
END //
DELIMITER ; 

-- ===========================================
-- 播放顺序管理存储过程
-- ===========================================

-- 删除现有的播放顺序相关存储过程
DROP PROCEDURE IF EXISTS GetPlaylistBySession;
DROP PROCEDURE IF EXISTS GetPlaylistRecursive;
DROP PROCEDURE IF EXISTS CreatePlaySession;
DROP PROCEDURE IF EXISTS GetAllPlaySessions;

-- ===========================================
-- 播放顺序1. 创建播放会话并添加播放记录
-- ===========================================
DELIMITER //
CREATE PROCEDURE CreatePlaySession(
    IN p_play_session_id VARCHAR(50),
    IN p_playlist_id VARCHAR(20)
)
BEGIN
    DECLARE done INT DEFAULT FALSE;
    DECLARE v_song_id VARCHAR(20);
    DECLARE v_prev_song_id VARCHAR(20) DEFAULT NULL;
    DECLARE first_song INT DEFAULT 1;
    
    -- 声明游标，获取歌单中的所有歌曲
    DECLARE song_cursor CURSOR FOR 
        SELECT ps.song_id 
        FROM PlaylistSong ps 
        WHERE ps.playlist_id = p_playlist_id 
        ORDER BY ps.song_id;  -- 可以根据需要调整排序规则
    
    DECLARE CONTINUE HANDLER FOR NOT FOUND SET done = TRUE;
    
    -- 检查播放会话是否已存在
    IF EXISTS (SELECT 1 FROM PlayOrder WHERE play_session_id = p_play_session_id) THEN
        SELECT 'error' as status, '播放会话已存在' as message;
    ELSE
        -- 开始添加播放记录
        OPEN song_cursor;
        read_loop: LOOP
            FETCH song_cursor INTO v_song_id;
            IF done THEN
                LEAVE read_loop;
            END IF;
            
            -- 插入播放记录
            INSERT INTO PlayOrder (song_id, prev_song_id, playlist_id, play_session_id)
            VALUES (v_song_id, v_prev_song_id, p_playlist_id, p_play_session_id);
            
            -- 更新上一首歌曲的next_song_id
            IF v_prev_song_id IS NOT NULL THEN
                UPDATE PlayOrder 
                SET next_song_id = v_song_id 
                WHERE song_id = v_prev_song_id 
                AND play_session_id = p_play_session_id;
            END IF;
            
            -- 设置当前歌曲为下一次循环的前一首歌曲
            SET v_prev_song_id = v_song_id;
            SET first_song = 0;
            
        END LOOP;
        CLOSE song_cursor;
        
        SELECT 'success' as status, 
               CONCAT('播放会话 ', p_play_session_id, ' 创建成功') as message,
               (SELECT COUNT(*) FROM PlayOrder WHERE play_session_id = p_play_session_id) as song_count;
    END IF;
END //
DELIMITER ;



-- ===========================================
-- 播放顺序2. 使用递归CTE查询完整播放列表
-- ===========================================
DELIMITER //
CREATE PROCEDURE GetPlaylistRecursive(
    IN p_play_session_id VARCHAR(50)
)
BEGIN
    -- 使用递归CTE查询完整的播放链表
    WITH RECURSIVE PlaylistChain AS (
        -- 基础情况：找到播放列表的开头（prev_song_id为NULL的记录）
        SELECT 
            po.play_order_id,
            po.song_id,
            s.song_name,
            a.artist_name,
            po.prev_song_id,
            po.next_song_id,
            po.playlist_id,
            p.playlist_name,
            po.play_session_id,
            1 as play_sequence,
            CAST(s.song_name AS CHAR(1000)) as play_path
        FROM PlayOrder po
        LEFT JOIN Song s ON po.song_id = s.song_id
        LEFT JOIN Artist a ON s.artist_id = a.artist_id
        LEFT JOIN Playlist p ON po.playlist_id = p.playlist_id
        WHERE po.play_session_id = p_play_session_id 
        AND po.prev_song_id IS NULL
        
        UNION ALL
        
        -- 递归情况：跟随next_song_id链条
        SELECT 
            po.play_order_id,
            po.song_id,
            s.song_name,
            a.artist_name,
            po.prev_song_id,
            po.next_song_id,
            po.playlist_id,
            p.playlist_name,
            po.play_session_id,
            pc.play_sequence + 1,
            CONCAT(pc.play_path, ' -> ', s.song_name)
        FROM PlayOrder po
        LEFT JOIN Song s ON po.song_id = s.song_id
        LEFT JOIN Artist a ON s.artist_id = a.artist_id
        LEFT JOIN Playlist p ON po.playlist_id = p.playlist_id
        INNER JOIN PlaylistChain pc ON po.prev_song_id = pc.song_id
        WHERE po.play_session_id = p_play_session_id
    )
    SELECT 
        play_sequence as '播放序号',
        song_id as '歌曲ID',
        song_name as '歌曲名称',
        artist_name as '歌手姓名',
        playlist_name as '所属歌单',
        play_session_id as '播放会话ID',
        play_path as '播放路径'
    FROM PlaylistChain
    ORDER BY play_sequence;
END //
DELIMITER ;

-- ===========================================
-- 播放顺序3. 获取指定播放会话的播放列表（非递归版本）
-- ===========================================
DELIMITER //
CREATE PROCEDURE GetPlaylistBySession(
    IN p_play_session_id VARCHAR(50)
)
BEGIN
    SELECT 
        po.play_order_id,
        po.song_id,
        s.song_name,
        a.artist_name,
        s.album,
        s.genre,
        s.duration,
        po.prev_song_id,
        prev_s.song_name as prev_song_name,
        po.next_song_id,
        next_s.song_name as next_song_name,
        po.playlist_id,
        p.playlist_name,
        po.created_at
    FROM PlayOrder po
    LEFT JOIN Song s ON po.song_id = s.song_id
    LEFT JOIN Artist a ON s.artist_id = a.artist_id
    LEFT JOIN Song prev_s ON po.prev_song_id = prev_s.song_id
    LEFT JOIN Song next_s ON po.next_song_id = next_s.song_id
    LEFT JOIN Playlist p ON po.playlist_id = p.playlist_id
    WHERE po.play_session_id = p_play_session_id
    ORDER BY po.created_at;
END //
DELIMITER ;

-- ===========================================
-- 播放顺序4. 获取所有播放会话统计信息
-- ===========================================
DELIMITER //
CREATE PROCEDURE GetAllPlaySessions()
BEGIN
    SELECT 
        play_session_id,
        playlist_id,
        COUNT(*) as song_count,
        MIN(created_at) as session_start,
        MAX(created_at) as session_end,
        TIMESTAMPDIFF(MINUTE, MIN(created_at), MAX(created_at)) as duration_minutes
    FROM PlayOrder
    GROUP BY play_session_id, playlist_id
    ORDER BY MIN(created_at) DESC;
END //
DELIMITER ;

 