new Vue({
    el: '#app',
    data: {
        // 原有数据
        songs: [],
        artists: [],
        filteredSongs: [],
        searchQuery: '',
        loading: false,
        dialogVisible: false,
        isEdit: false,
        dialogTitle: '添加歌曲',
        songForm: {
            song_name: '',
            artist_id: '',
            album: '',
            release_date: '',
            duration: 0,
            genre: ''
        },
        rules: {
            song_name: [
                { required: true, message: '请输入歌曲名称', trigger: 'blur' }
            ],
            artist_id: [
                { required: true, message: '请选择歌手', trigger: 'change' }
            ]
        },
        
        // 查询功能数据
        activeTab: 'songs',
        queryTypes: [],
        selectedQueryType: '',
        currentQuery: null,
        queryParams: '',
        queryResults: [],
        queryColumns: [],
        
        // 数据更新功能数据
        updateTypes: [],
        selectedUpdateType: '',
        currentUpdate: null,
        updateForm: {
            playlist_id: '',
            song_name: '',
            artist_name: '',
            artist_id: ''
        },
        updateResult: null,
        updateLoading: false,
        playlists: [],
        searchedArtists: [],
        
        // 创建歌单相关数据
        newPlaylistName: '',
        createPlaylistLoading: false,
        
        // 高级搜索功能数据
        advancedSearchDialogVisible: false,
        advancedSearchForm: {
            keyword: '',
            genre: '',
            year_from: null,
            year_to: null,
            limit: null
        },
        advancedSearchLoading: false,
        searchResultStats: null,
        isAdvancedSearchActive: false,
        
        // 播放顺序管理数据
        playOrderForm: {
            playlist_id: '',
            session_name: ''
        },
        playOrderLoading: false,
        playSessions: [],
        currentPlaylist: [],
        playSessionDetails: [],
        currentSessionId: ''
    },
    created() {
        this.fetchSongs();
        this.fetchArtists();
        this.fetchQueryTypes();
        this.fetchUpdateTypes();
        this.fetchPlaylists();
        this.loadPlaySessions();  // 加载播放会话
    },
    methods: {
        // 获取所有歌曲
        async fetchSongs() {
            this.loading = true;
            try {
                const response = await axios.get('/api/songs');
                this.songs = response.data;
                this.filteredSongs = [...this.songs];
            } catch (error) {
                this.$message.error('获取歌曲列表失败');
                console.error('Error:', error);
            }
            this.loading = false;
        },

        // 获取所有歌手
        async fetchArtists() {
            try {
                const response = await axios.get('/api/artists');
                this.artists = response.data;
            } catch (error) {
                this.$message.error('获取歌手列表失败');
                console.error('Error:', error);
            }
        },

        // 搜索歌曲
        handleSearch() {
            // 如果高级搜索处于激活状态，先重置
            if (this.isAdvancedSearchActive) {
                this.isAdvancedSearchActive = false;
                this.searchResultStats = null;
            }
            
            const query = this.searchQuery.toLowerCase();
            this.filteredSongs = this.songs.filter(song => 
                song.song_name.toLowerCase().includes(query) ||
                song.artist_name.toLowerCase().includes(query) ||
                (song.album && song.album.toLowerCase().includes(query))
            );
        },

        // 显示高级搜索弹窗
        showAdvancedSearchDialog() {
            this.advancedSearchDialogVisible = true;
        },

        // 高级搜索歌曲
        async handleAdvancedSearchSubmit() {
            // 检查是否至少填写了一个搜索条件
            const hasSearchCriteria = this.advancedSearchForm.keyword || 
                                    this.advancedSearchForm.genre || 
                                    this.advancedSearchForm.year_from || 
                                    this.advancedSearchForm.year_to;
            
            if (!hasSearchCriteria) {
                this.$message.warning('请至少填写一个搜索条件');
                return;
            }

            this.advancedSearchLoading = true;
            try {
                const params = new URLSearchParams();
                
                if (this.advancedSearchForm.keyword) {
                    params.append('keyword', this.advancedSearchForm.keyword);
                }
                if (this.advancedSearchForm.genre) {
                    params.append('genre', this.advancedSearchForm.genre);
                }
                if (this.advancedSearchForm.year_from) {
                    params.append('year_from', this.advancedSearchForm.year_from);
                }
                if (this.advancedSearchForm.year_to) {
                    params.append('year_to', this.advancedSearchForm.year_to);
                }
                if (this.advancedSearchForm.limit) {
                    params.append('limit', this.advancedSearchForm.limit);
                }

                const response = await axios.get(`/api/songs/advanced-search?${params.toString()}`);
                
                // 更新歌曲列表为搜索结果
                this.filteredSongs = response.data.songs;
                this.searchResultStats = response.data;
                this.isAdvancedSearchActive = true;
                
                // 清除普通搜索
                this.searchQuery = '';
                
                // 关闭弹窗
                this.advancedSearchDialogVisible = false;
                
                this.$message.success(`找到 ${response.data.count} 首匹配的歌曲`);
                
            } catch (error) {
                if (error.response && error.response.data && error.response.data.error) {
                    this.$message.error(error.response.data.error);
                } else {
                    this.$message.error('高级搜索失败');
                }
                console.error('Advanced search error:', error);
            }
            this.advancedSearchLoading = false;
        },

        // 清空高级搜索表单
        clearAdvancedSearch() {
            this.advancedSearchForm = {
                keyword: '',
                genre: '',
                year_from: null,
                year_to: null,
                limit: null
            };
        },

        // 重置到正常视图
        resetToNormalView() {
            // 清空高级搜索表单
            this.clearAdvancedSearch();
            
            // 清空普通搜索
            this.searchQuery = '';
            
            // 重置歌曲列表为全部歌曲
            this.filteredSongs = [...this.songs];
            
            // 重置搜索状态
            this.isAdvancedSearchActive = false;
            this.searchResultStats = null;
            
            // 关闭高级搜索弹窗（如果打开的话）
            this.advancedSearchDialogVisible = false;
            
            // 提示用户
            this.$message.success('已重置为显示全部歌曲');
        },

        // 显示添加对话框
        showAddDialog() {
            this.isEdit = false;
            this.dialogTitle = '添加歌曲';
            this.songForm = {
                song_name: '',
                artist_id: '',
                album: '',
                release_date: '',
                duration: 0,
                genre: ''
            };
            this.dialogVisible = true;
        },

        // 显示编辑对话框
        handleEdit(song) {
            this.isEdit = true;
            this.dialogTitle = '编辑歌曲';
            this.songForm = { 
                song_id: song.song_id,
                song_name: song.song_name,
                artist_id: song.artist_id,
                album: song.album,
                release_date: song.release_date,
                duration: song.duration,
                genre: song.genre
            };
            this.dialogVisible = true;
        },

        // 处理表单提交
        async handleSubmit() {
            this.$refs.songForm.validate(async (valid) => {
                if (valid) {
                    try {
                        if (this.isEdit) {
                            await axios.put(`/api/songs/${this.songForm.song_id}`, this.songForm);
                            this.$message.success('歌曲更新成功');
                        } else {
                            const response = await axios.post('/api/songs', this.songForm);
                            if (response.data.song_id) {
                                this.$message.success(`歌曲添加成功！生成的歌曲ID: ${response.data.song_id}`);
                            } else {
                                this.$message.success('歌曲添加成功');
                            }
                        }
                        this.dialogVisible = false;
                        this.fetchSongs();
                    } catch (error) {
                        if (error.response && error.response.data && error.response.data.error) {
                            this.$message.error(error.response.data.error);
                        } else {
                            this.$message.error(this.isEdit ? '更新失败' : '添加失败');
                        }
                        console.error('Error:', error);
                    }
                }
            });
        },

        // 删除歌曲
        async handleDelete(song) {
            try {
                await this.$confirm('确认删除该歌曲?', '提示', {
                    confirmButtonText: '确定',
                    cancelButtonText: '取消',
                    type: 'warning'
                });
                
                await axios.delete(`/api/songs/${song.song_id}`);
                this.$message.success('删除成功');
                this.fetchSongs();
            } catch (error) {
                if (error !== 'cancel') {
                    this.$message.error('删除失败');
                    console.error('Error:', error);
                }
            }
        },

        // 格式化时长
        formatDuration(seconds) {
            if (!seconds) return '0:00';
            const minutes = Math.floor(seconds / 60);
            const remainingSeconds = seconds % 60;
            return `${minutes}:${remainingSeconds.toString().padStart(2, '0')}`;
        },

        // 格式化播放量
        formatPlayCount(count) {
            if (!count) return '0';
            if (count >= 100000000) {
                return (count / 100000000).toFixed(1) + '亿';
            } else if (count >= 10000) {
                return (count / 10000).toFixed(1) + '万';
            } else {
                return count.toString();
            }
        },

        // 根据歌手ID获取歌手名称
        getArtistName(artistId) {
            const artist = this.artists.find(a => a.artist_id === artistId);
            return artist ? artist.artist_name : '未知歌手';
        },

        // ========================================
        // 查询功能相关方法
        // ========================================

        // 获取查询类型列表
        async fetchQueryTypes() {
            try {
                const response = await axios.get('/api/query/types');
                this.queryTypes = response.data.query_types;
            } catch (error) {
                this.$message.error('获取查询类型失败');
                console.error('Error:', error);
            }
        },

        // 选项卡切换
        handleTabClick(tab) {
            this.activeTab = tab.name;
            if (tab.name === 'queries') {
                this.clearQueryResults();
            }
        },

        // 查询类型选择变化
        onQueryTypeChange(queryId) {
            this.currentQuery = this.queryTypes.find(q => q.id === queryId);
            this.queryParams = '';
            this.clearQueryResults();
        },

        // 获取查询参数输入框的占位符
        getQueryPlaceholder() {
            if (!this.currentQuery || !this.currentQuery.params) return '';
            const param = this.currentQuery.params[0];
            return `请输入${param.description}`;
        },

        // 执行查询
        async executeQuery() {
            if (!this.currentQuery) {
                this.$message.warning('请选择查询类型');
                return;
            }
            
            // 检查必需参数（某些查询类型可以没有参数）
            const optionalParamQueries = ['high-play-artists', 'top-songs-artists'];
            if (!optionalParamQueries.includes(this.selectedQueryType) && !this.queryParams.trim()) {
                this.$message.warning('请输入查询参数');
                return;
            }

            this.loading = true;
            try {
                let response;
                const params = {};
                
                // 根据查询类型设置参数
                switch (this.selectedQueryType) {
                    case 'artists-by-album':
                        params.album = this.queryParams;
                        break;
                    case 'songs-by-playlist':
                        params.playlist_name = this.queryParams;
                        break;
                    case 'high-play-artists-in-playlist':
                        const playlistParams = this.queryParams.split(',');
                        params.playlist_name = playlistParams[0]?.trim();
                        params.min_play_count = playlistParams[1]?.trim() || '3000000';
                        break;
                    case 'artists-after-year':
                        params.year = this.queryParams;
                        break;
                    case 'songs-by-genre':
                        params.genre = this.queryParams;
                        break;
                    case 'high-play-artists':
                        params.min_plays = this.queryParams || '1000000';
                        break;
                    case 'top-songs-artists':
                        params.limit = this.queryParams || '3';
                        break;
                    case 'recursive-play-sequence':
                        const playParams = this.queryParams.split(',');
                        params.user_id = playParams[0]?.trim();
                        params.start_song_id = playParams[1]?.trim();
                        params.session_id = playParams[2]?.trim() || '';
                        break;
                    case 'user-play-sessions':
                        const userParams = this.queryParams.split(',');
                        params.user_id = userParams[0]?.trim();
                        params.limit = userParams[1]?.trim() || '20';
                        break;
                }

                response = await axios.get(`/api/query/${this.selectedQueryType}`, { params });
                this.processQueryResults(response.data);
                this.$message.success('查询完成');
                
            } catch (error) {
                this.$message.error('查询失败：' + (error.response?.data?.error || error.message));
                console.error('Query Error:', error);
            }
            this.loading = false;
        },

        // 处理查询结果
        processQueryResults(data) {
            // 根据查询类型处理结果数据
            switch (this.selectedQueryType) {
                case 'artists-by-album':
                    this.queryResults = data.artists || [];
                    this.queryColumns = [
                        { prop: 'artist_name', label: '歌手名称', width: '200' },
                        { prop: 'birth_date', label: '出生日期', width: '150' },
                        { prop: 'description', label: '个人简介', width: '300' }
                    ];
                    break;
                    
                case 'songs-by-playlist':
                    this.queryResults = data.songs || [];
                    this.queryColumns = [
                        { prop: 'song_name', label: '歌曲名称', width: '200' },
                        { prop: 'artist_name', label: '歌手', width: '150' },
                        { prop: 'album', label: '专辑', width: '150' }
                    ];
                    break;
                    

                    
                case 'high-play-artists-in-playlist':
                    this.queryResults = data.artists || [];
                    this.queryColumns = [
                        { prop: 'artist_name', label: '歌手名称', width: '200' },
                        { prop: 'max_play_count', label: '最高播放量', width: '150' },
                        { prop: 'total_songs', label: '歌曲总数', width: '120' },
                        { prop: 'avg_play_count', label: '平均播放量', width: '150' }
                    ];
                    break;
                    
                case 'recursive-play-sequence':
                    this.queryResults = data.play_sequence || [];
                    this.queryColumns = [
                        { prop: 'song_name', label: '歌曲名称', width: '200' },
                        { prop: 'artist_name', label: '歌手', width: '150' },
                        { prop: 'played_at', label: '播放时间', width: '180' },
                        { prop: 'sequence_number', label: '播放顺序', width: '100' }
                    ];
                    break;
                    
                case 'user-play-sessions':
                    this.queryResults = data.sessions || [];
                    this.queryColumns = [
                        { prop: 'session_id', label: '会话ID', width: '150' },
                        { prop: 'session_start', label: '开始时间', width: '180' },
                        { prop: 'session_end', label: '结束时间', width: '180' },
                        { prop: 'song_count', label: '歌曲数量', width: '120' }
                    ];
                    break;
                    
                case 'artists-after-year':
                    this.queryResults = data.artists || [];
                    this.queryColumns = [
                        { prop: 'artist_name', label: '歌手名称', width: '200' },
                        { prop: 'birth_date', label: '出生日期', width: '150' },
                        { prop: 'nationality', label: '国籍', width: '120' },
                        { prop: 'debut_year', label: '出道年份', width: '120' }
                    ];
                    break;
                    
                case 'songs-by-genre':
                    this.queryResults = data.songs || [];
                    this.queryColumns = [
                        { prop: 'song_name', label: '歌曲名称', width: '200' },
                        { prop: 'artist_name', label: '歌手', width: '150' },
                        { prop: 'album', label: '专辑', width: '150' },
                        { prop: 'release_date', label: '发行日期', width: '120' },
                        { prop: 'play_count', label: '播放量', width: '120' }
                    ];
                    break;
                    
                case 'high-play-artists':
                    this.queryResults = data.artists || [];
                    this.queryColumns = [
                        { prop: 'artist_name', label: '歌手名称', width: '200' },
                        { prop: 'max_favorite_count', label: '最高收藏量', width: '150' },
                        { prop: 'total_songs', label: '歌曲总数', width: '120' },
                        { prop: 'avg_favorite_count', label: '平均收藏量', width: '150' }
                    ];
                    break;
                    
                case 'top-songs-artists':
                    this.queryResults = data.top_songs || [];
                    this.queryColumns = [
                        { prop: 'song_name', label: '歌曲名称', width: '200' },
                        { prop: 'artist_name', label: '歌手', width: '150' },
                        { prop: 'play_count', label: '播放量', width: '120' },
                        { prop: 'album', label: '专辑', width: '150' },
                        { prop: 'genre', label: '风格', width: '120' }
                    ];
                    break;
                    
                default:
                    this.queryResults = [];
                    this.queryColumns = [];
            }
        },

        // 清空查询结果
        clearQueryResults() {
            this.queryResults = [];
            this.queryColumns = [];
        },

        // ========================================
        // 数据更新功能相关方法
        // ========================================

        // 获取更新操作类型列表
        async fetchUpdateTypes() {
            try {
                const response = await axios.get('/api/update/types');
                this.updateTypes = response.data.update_types;
            } catch (error) {
                this.$message.error('获取更新操作类型失败');
                console.error('Error:', error);
            }
        },

        // 获取歌单
        async fetchPlaylists() {
            try {
                const response = await axios.get('/api/playlists');
                this.playlists = response.data;
            } catch (error) {
                this.$message.error('获取歌单失败');
                console.error('Error:', error);
            }
        },

        // 更新类型选择变化
        onUpdateTypeChange(updateId) {
            this.currentUpdate = this.updateTypes.find(u => u.id === updateId);
            this.resetUpdateForm();
            this.updateResult = null;
        },

        // 重置更新表单
        resetUpdateForm() {
            this.updateForm = {
                playlist_id: '',
                song_name: '',
                artist_name: '',
                artist_id: '',
                birth_date: '',
                nationality: '',
                gender: '男',
                debut_year: null,
                description: ''
            };
            this.searchedArtists = [];
        },

        // 获取更新按钮类型
        getUpdateButtonType() {
            if (!this.currentUpdate) return 'primary';
            return this.currentUpdate.method === 'DELETE' ? 'danger' : 'primary';
        },

        // 获取更新按钮图标
        getUpdateButtonIcon() {
            if (!this.currentUpdate) return 'el-icon-check';
            switch (this.currentUpdate.method) {
                case 'DELETE': return 'el-icon-delete';
                case 'POST': return 'el-icon-plus';
                default: return 'el-icon-check';
            }
        },

        // 获取更新按钮文字
        getUpdateButtonText() {
            if (!this.currentUpdate) return '执行操作';
            switch (this.currentUpdate.method) {
                case 'DELETE': return '删除';
                case 'POST': return '添加';
                default: return '执行操作';
            }
        },

        // 执行更新操作
        async executeUpdate() {
            if (!this.currentUpdate) {
                this.$message.warning('请选择更新操作类型');
                return;
            }

            // 验证表单
            if (!this.validateUpdateForm()) {
                return;
            }

            // 危险操作确认
            if (this.currentUpdate.method === 'DELETE') {
                try {
                    await this.$confirm('确认执行删除操作？此操作不可撤销。', '危险操作确认', {
                        confirmButtonText: '确定删除',
                        cancelButtonText: '取消',
                        type: 'warning'
                    });
                } catch {
                    return; // 用户取消
                }
            }

            this.updateLoading = true;
            this.updateResult = null;

            try {
                let response;
                let endpoint;

                // 添加歌手使用特殊的API端点
                if (this.currentUpdate.id === 'add-artist') {
                    endpoint = '/api/artists';
                } else {
                    endpoint = `/api/update/${this.currentUpdate.id}`;
                }

                switch (this.currentUpdate.method) {
                    case 'DELETE':
                        response = await axios.delete(endpoint, { data: this.updateForm });
                        break;
                    case 'POST':
                        response = await axios.post(endpoint, this.updateForm);
                        break;
                    default:
                        throw new Error('不支持的HTTP方法');
                }

                this.updateResult = {
                    success: true,
                    message: response.data.message,
                    details: response.data.details || response.data.artist_id
                };

                this.$message.success('操作执行成功');
                
                // 刷新相关数据
                if (this.currentUpdate.id.includes('playlist')) {
                    this.fetchPlaylists();
                }
                if (this.currentUpdate.id === 'delete-artist' || this.currentUpdate.id === 'add-artist') {
                    this.fetchArtists();
                    this.fetchSongs();
                }

            } catch (error) {
                this.updateResult = {
                    success: false,
                    message: error.response?.data?.error || error.message,
                    details: error.response?.data?.details || null
                };

                this.$message.error('操作执行失败');
                console.error('Update Error:', error);
            }

            this.updateLoading = false;
        },

        // 根据歌手名称搜索歌手
        async searchArtistsByName() {
            if (!this.updateForm.artist_name.trim()) {
                this.searchedArtists = [];
                this.updateForm.artist_id = '';
                return;
            }

            try {
                const response = await axios.post('/api/artists/search-by-name', {
                    artist_name: this.updateForm.artist_name.trim()
                });
                
                if (response.data.success) {
                    this.searchedArtists = response.data.data;
                    
                    // 如果只有一个歌手，自动选中
                    if (this.searchedArtists.length === 1) {
                        this.updateForm.artist_id = this.searchedArtists[0].artist_id;
                    } else {
                        this.updateForm.artist_id = '';
                    }
                    
                    this.$message.success(response.data.message);
                } else {
                    this.searchedArtists = [];
                    this.updateForm.artist_id = '';
                    this.$message.warning('未找到匹配的歌手');
                }
            } catch (error) {
                this.searchedArtists = [];
                this.updateForm.artist_id = '';
                this.$message.error('搜索歌手失败: ' + (error.response?.data?.error || error.message));
                console.error('Error:', error);
            }
        },

        // 验证更新表单
        validateUpdateForm() {
            if (this.currentUpdate.id.includes('playlist')) {
                if (!this.updateForm.playlist_id) {
                    this.$message.warning('请选择歌单');
                    return false;
                }
                if (!this.updateForm.song_name.trim()) {
                    this.$message.warning('请输入歌曲名称');
                    return false;
                }
            } else if (this.currentUpdate.id === 'delete-artist') {
                if (!this.updateForm.artist_name.trim()) {
                    this.$message.warning('请输入歌手名称');
                    return false;
                }
                if (this.searchedArtists.length > 1 && !this.updateForm.artist_id) {
                    this.$message.warning('请选择要删除的具体歌手');
                    return false;
                }
            } else if (this.currentUpdate.id === 'add-artist') {
                if (!this.updateForm.artist_name.trim()) {
                    this.$message.warning('请输入歌手名称');
                    return false;
                }
            }
            return true;
        },



        // ========================================
        // 创建歌单功能相关方法
        // ========================================

        // 创建新歌单
        async createPlaylist() {
            if (!this.newPlaylistName.trim()) {
                this.$message.warning('请输入歌单名称');
                return;
            }

            this.createPlaylistLoading = true;
            try {
                const response = await axios.post('/api/playlists', {
                    playlist_name: this.newPlaylistName.trim()
                });

                this.$message.success('歌单创建成功！');
                
                // 重置表单
                this.newPlaylistName = '';
                
                // 刷新歌单列表
                await this.fetchPlaylists();
                
            } catch (error) {
                const errorMsg = error.response?.data?.error || '创建歌单失败';
                this.$message.error(errorMsg);
                console.error('Create Playlist Error:', error);
            }
            this.createPlaylistLoading = false;
        },

        // ========================================
        // 播放顺序管理功能相关方法
        // ========================================

        // 创建播放会话
        async createPlaySession() {
            if (!this.playOrderForm.playlist_id) {
                this.$message.warning('请选择歌单');
                return;
            }
            
            if (!this.playOrderForm.session_name.trim()) {
                this.$message.warning('请输入会话名称');
                return;
            }

            this.playOrderLoading = true;
            try {
                const response = await axios.post('/api/play-sessions', {
                    playlist_id: this.playOrderForm.playlist_id,
                    session_name: this.playOrderForm.session_name.trim()
                });

                if (response.data.success) {
                    this.$message.success(response.data.message);
                    
                    // 重置表单
                    this.playOrderForm = {
                        playlist_id: '',
                        session_name: ''
                    };
                    
                    // 刷新播放会话列表
                    await this.loadPlaySessions();
                } else {
                    this.$message.error(response.data.error);
                }
                
            } catch (error) {
                const errorMsg = error.response?.data?.error || '创建播放会话失败';
                this.$message.error(errorMsg);
                console.error('Create Play Session Error:', error);
            }
            this.playOrderLoading = false;
        },

        // 查看递归播放列表
        async viewRecursivePlaylist(sessionId) {
            try {
                const response = await axios.get(`/api/play-sessions/${sessionId}/recursive`);
                this.currentPlaylist = response.data.playlist;
                this.currentSessionId = sessionId;
                
                // 清空其他视图
                this.playSessionDetails = [];
                
                this.$message.success(`已加载 ${response.data.total_songs} 首歌曲的递归播放列表`);
            } catch (error) {
                this.$message.error('获取递归播放列表失败');
                console.error('Error:', error);
            }
        },

        // 查看播放会话详情
        async viewPlaySessionDetails(sessionId) {
            try {
                const response = await axios.get(`/api/play-sessions/${sessionId}/details`);
                this.playSessionDetails = response.data.details;
                this.currentSessionId = sessionId;
                
                // 清空其他视图
                this.currentPlaylist = [];
                
                this.$message.success(`已加载播放会话详情，共 ${response.data.total_songs} 首歌曲`);
            } catch (error) {
                this.$message.error('获取播放会话详情失败');
                console.error('Error:', error);
            }
        },

        // 加载播放会话
        async loadPlaySessions() {
            try {
                const response = await axios.get('/api/play-sessions');
                this.playSessions = response.data;
            } catch (error) {
                this.$message.error('加载播放会话失败');
                console.error('Error:', error);
            }
        }
    }
}); 