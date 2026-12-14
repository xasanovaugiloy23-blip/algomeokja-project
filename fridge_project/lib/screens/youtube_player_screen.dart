import 'package:flutter/material.dart';
import 'package:url_launcher/url_launcher.dart';
import 'package:youtube_player_iframe/youtube_player_iframe.dart';

class YoutubePlayerScreen extends StatefulWidget {
  final String youtubeUrl;
  final String recipeName;

  const YoutubePlayerScreen({
    super.key,
    required this.youtubeUrl,
    required this.recipeName,
  });

  @override
  State<YoutubePlayerScreen> createState() => _YoutubePlayerScreenState();
}

class _YoutubePlayerScreenState extends State<YoutubePlayerScreen> {
  YoutubePlayerController? _controller;
  bool _isSearchUrl = false;

  @override
  void initState() {
    super.initState();

    final videoId = YoutubePlayerController.convertUrlToId(widget.youtubeUrl);

    // 실제 YouTube 영상인지 확인
    if (videoId != null && videoId.isNotEmpty) {
      _controller = YoutubePlayerController.fromVideoId(
        videoId: videoId,
        autoPlay: true,
        params: const YoutubePlayerParams(
          showControls: true,
          showFullscreenButton: true,
          mute: false,
          enableCaption: true,
          interfaceLanguage: 'ko',
          privacyEnhancedMode: true,
        ),
      );
    } else {
      // 검색 URL인 경우
      _isSearchUrl = true;

      WidgetsBinding.instance.addPostFrameCallback((_) {
        _openSearchUrl();
      });
    }
  }

  Future<void> _openSearchUrl() async {
    final uri = Uri.tryParse(widget.youtubeUrl);

    if (uri == null) {
      return;
    }

    try {
      await launchUrl(uri, mode: LaunchMode.externalApplication);
    } catch (e) {
      if (!mounted) return;

      ScaffoldMessenger.of(
        context,
      ).showSnackBar(const SnackBar(content: Text('YouTube를 열 수 없어요.')));
    }
  }

  @override
  void dispose() {
    _controller?.close();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    // 검색 URL
    if (_isSearchUrl) {
      return Scaffold(
        backgroundColor: const Color(0xffF8FAF7),
        appBar: AppBar(
          backgroundColor: const Color(0xffF8FAF7),
          elevation: 0,
          foregroundColor: Colors.black,
          title: const Text(
            '레시피 영상',
            style: TextStyle(fontWeight: FontWeight.bold),
          ),
        ),
        body: Center(
          child: Padding(
            padding: const EdgeInsets.all(30),
            child: Column(
              mainAxisAlignment: MainAxisAlignment.center,
              children: [
                const Icon(
                  Icons.play_circle_outline,
                  size: 70,
                  color: Color(0xff5DAE45),
                ),

                const SizedBox(height: 20),

                Text(
                  '${widget.recipeName} 영상을 검색했어요.',
                  textAlign: TextAlign.center,
                  style: const TextStyle(
                    fontSize: 19,
                    fontWeight: FontWeight.bold,
                  ),
                ),

                const SizedBox(height: 10),

                const Text(
                  'YouTube에서 레시피 영상을 확인해주세요.',
                  textAlign: TextAlign.center,
                  style: TextStyle(color: Colors.grey, fontSize: 15),
                ),

                const SizedBox(height: 25),

                SizedBox(
                  width: double.infinity,
                  height: 52,
                  child: ElevatedButton.icon(
                    onPressed: _openSearchUrl,
                    icon: const Icon(Icons.open_in_new),
                    label: const Text(
                      'YouTube에서 영상 보기',
                      style: TextStyle(
                        fontSize: 16,
                        fontWeight: FontWeight.bold,
                      ),
                    ),
                    style: ElevatedButton.styleFrom(
                      backgroundColor: const Color(0xff5DAE45),
                      foregroundColor: Colors.white,
                      elevation: 0,
                      shape: RoundedRectangleBorder(
                        borderRadius: BorderRadius.circular(16),
                      ),
                    ),
                  ),
                ),
              ],
            ),
          ),
        ),
      );
    }

    // 실제 영상 URL
    return Scaffold(
      backgroundColor: Colors.black,

      appBar: AppBar(
        backgroundColor: Colors.black,
        foregroundColor: Colors.white,
        title: Text(
          widget.recipeName,
          style: const TextStyle(fontWeight: FontWeight.bold),
        ),
      ),

      body: Center(
        child: _controller == null
            ? const CircularProgressIndicator(color: Colors.white)
            : YoutubePlayer(controller: _controller!, aspectRatio: 16 / 9),
      ),
    );
  }
}
