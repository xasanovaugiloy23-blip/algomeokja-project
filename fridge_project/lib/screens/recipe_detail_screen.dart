import 'package:flutter/material.dart';
import '../services/api_service.dart';
import 'youtube_player_screen.dart';

class RecipeDetailScreen extends StatefulWidget {
  final Map<String, dynamic> recipe;

  const RecipeDetailScreen({super.key, required this.recipe});

  @override
  State<RecipeDetailScreen> createState() => _RecipeDetailScreenState();
}

class _RecipeDetailScreenState extends State<RecipeDetailScreen> {
  String _instructions = '';
  bool _isLoadingInstructions = false;
  String? _instructionError;
  String _selectedLanguage = '한국어';

  @override
  void initState() {
    super.initState();

    _instructions = '';

    // 기존 조리법이 있어도 AI에게 요청
    _generateInstructions();
  }

  Future<void> _generateInstructions() async {
    if (_isLoadingInstructions) return;

    setState(() {
      _isLoadingInstructions = true;
      _instructionError = null;
    });

    try {
      final name = widget.recipe['name']?.toString() ?? '이름 없는 레시피';

      final ingredients = List<String>.from(widget.recipe['ingredients'] ?? []);

      final result = await ApiService.generateRecipeInstructions(
        name,
        ingredients,
        language: _selectedLanguage,
      );

      if (!mounted) return;

      setState(() {
        _instructions = result;
        _isLoadingInstructions = false;
      });
    } catch (e) {
      if (!mounted) return;

      setState(() {
        _isLoadingInstructions = false;
        _instructionError = 'AI 조리법을 불러오지 못했습니다.';
      });

      debugPrint('AI 조리법 생성 오류: $e');
    }
  }

  @override
  Widget build(BuildContext context) {
    final name = widget.recipe['name']?.toString() ?? '이름 없는 레시피';

    final image = widget.recipe['image']?.toString() ?? '';

    final ingredients = List<String>.from(widget.recipe['ingredients'] ?? []);

    final matched = List<String>.from(
      widget.recipe['matched_ingredients'] ?? [],
    );

    final missing = List<String>.from(
      widget.recipe['missing_ingredients'] ?? [],
    );

    final youtube = widget.recipe['youtube_link']?.toString() ?? '';

    return Scaffold(
      backgroundColor: const Color(0xffF8FAF7),

      appBar: AppBar(
        backgroundColor: const Color(0xffF8FAF7),
        elevation: 0,
        title: const Text(
          '레시피 상세',
          style: TextStyle(fontWeight: FontWeight.bold, color: Colors.black),
        ),
        iconTheme: const IconThemeData(color: Colors.black),
      ),

      body: SingleChildScrollView(
        padding: const EdgeInsets.only(bottom: 30),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            // 음식 이미지
            if (image.isNotEmpty)
              Image.network(
                image,
                width: double.infinity,
                height: 280,
                fit: BoxFit.cover,
                errorBuilder: (context, error, stackTrace) {
                  return _imagePlaceholder();
                },
              )
            else
              _imagePlaceholder(),

            Padding(
              padding: const EdgeInsets.all(20),
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  // 레시피 이름
                  Text(
                    name,
                    style: const TextStyle(
                      fontSize: 28,
                      fontWeight: FontWeight.bold,
                    ),
                  ),

                  const SizedBox(height: 25),

                  // 가지고 있는 재료
                  if (matched.isNotEmpty) ...[
                    const Text(
                      '✓ 가지고 있는 재료',
                      style: TextStyle(
                        fontSize: 17,
                        fontWeight: FontWeight.bold,
                        color: Color(0xff5DAE45),
                      ),
                    ),

                    const SizedBox(height: 10),

                    Wrap(
                      spacing: 8,
                      runSpacing: 8,
                      children: matched.map((ingredient) {
                        return _ingredientChip(
                          ingredient,
                          const Color(0xffE8F5E3),
                        );
                      }).toList(),
                    ),

                    const SizedBox(height: 25),
                  ],

                  // 필요한 재료
                  if (missing.isNotEmpty) ...[
                    const Text(
                      '＋ 필요한 재료',
                      style: TextStyle(
                        fontSize: 17,
                        fontWeight: FontWeight.bold,
                        color: Colors.orange,
                      ),
                    ),

                    const SizedBox(height: 10),

                    Wrap(
                      spacing: 8,
                      runSpacing: 8,
                      children: missing.map((ingredient) {
                        return _ingredientChip(
                          ingredient,
                          const Color(0xfffff3e0),
                        );
                      }).toList(),
                    ),

                    const SizedBox(height: 25),
                  ],

                  // 전체 재료
                  const Text(
                    '🥘 전체 재료',
                    style: TextStyle(fontSize: 20, fontWeight: FontWeight.bold),
                  ),

                  const SizedBox(height: 12),

                  ...ingredients.map(
                    (ingredient) => Padding(
                      padding: const EdgeInsets.only(bottom: 8),
                      child: Row(
                        children: [
                          const Icon(
                            Icons.circle,
                            size: 7,
                            color: Color(0xff5DAE45),
                          ),
                          const SizedBox(width: 10),
                          Expanded(
                            child: Text(
                              ingredient,
                              style: const TextStyle(fontSize: 16),
                            ),
                          ),
                        ],
                      ),
                    ),
                  ),

                  const SizedBox(height: 30),

                  // 조리법 언어 선택
                  Row(
                    mainAxisAlignment: MainAxisAlignment.spaceBetween,
                    children: [
                      const Text(
                        '조리법 언어',
                        style: TextStyle(
                          fontSize: 16,
                          fontWeight: FontWeight.bold,
                        ),
                      ),
                      DropdownButton<String>(
                        value: _selectedLanguage,
                        underline: const SizedBox(),
                        items: const [
                          DropdownMenuItem(
                            value: '한국어',
                            child: Text('🇰🇷 한국어'),
                          ),
                          DropdownMenuItem(
                            value: 'English',
                            child: Text('🇺🇸 English'),
                          ),
                          DropdownMenuItem(
                            value: "O'zbekcha",
                            child: Text("🇺🇿 O'zbekcha"),
                          ),
                        ],
                        onChanged: (value) {
                          if (value == null) return;

                          setState(() {
                            _selectedLanguage = value;
                            _instructions = '';
                          });

                          _generateInstructions();
                        },
                      ),
                    ],
                  ),

                  const SizedBox(height: 20),

                  // 만드는 방법
                  const Text(
                    '👨‍🍳 만드는 방법',

                    style: TextStyle(fontSize: 20, fontWeight: FontWeight.bold),
                  ),

                  const SizedBox(height: 15),

                  Container(
                    width: double.infinity,
                    padding: const EdgeInsets.all(18),
                    decoration: BoxDecoration(
                      color: Colors.white,
                      borderRadius: BorderRadius.circular(18),
                    ),
                    child: _buildInstructions(),
                  ),

                  const SizedBox(height: 30),

                  // 영상 보기
                  if (youtube.isNotEmpty)
                    SizedBox(
                      width: double.infinity,
                      height: 55,
                      child: ElevatedButton.icon(
                        onPressed: () {
                          Navigator.push(
                            context,
                            MaterialPageRoute(
                              builder: (context) => YoutubePlayerScreen(
                                youtubeUrl: youtube,
                                recipeName: name,
                              ),
                            ),
                          );
                        },
                        icon: const Icon(Icons.play_circle_outline),
                        label: const Text(
                          '레시피 영상 보기',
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
          ],
        ),
      ),
    );
  }

  // ======================
  // AI 조리법 화면
  // ======================

  Widget _buildInstructions() {
    // AI 생성 중
    if (_isLoadingInstructions) {
      return const Padding(
        padding: EdgeInsets.symmetric(vertical: 20),
        child: Column(
          children: [
            CircularProgressIndicator(color: Color(0xff5DAE45)),
            SizedBox(height: 15),
            Text(
              'AI가 맛있는 조리법을 만들고 있어요...',
              style: TextStyle(fontSize: 15, color: Colors.black54),
            ),
          ],
        ),
      );
    }

    // 오류
    if (_instructionError != null) {
      return Column(
        children: [
          const Icon(Icons.error_outline, size: 40, color: Colors.orange),
          const SizedBox(height: 10),
          Text(
            _instructionError!,
            style: const TextStyle(fontSize: 15, color: Colors.black54),
            textAlign: TextAlign.center,
          ),
          const SizedBox(height: 15),
          OutlinedButton(
            onPressed: _generateInstructions,
            child: const Text('다시 시도'),
          ),
        ],
      );
    }

    // 조리법
    if (_instructions.isNotEmpty) {
      return Text(
        _instructions,
        style: const TextStyle(
          fontSize: 15,
          height: 1.7,
          color: Colors.black87,
        ),
      );
    }

    return const Text(
      '조리법을 불러올 수 없습니다.',
      style: TextStyle(fontSize: 15, color: Colors.black54),
    );
  }

  Widget _imagePlaceholder() {
    return Container(
      width: double.infinity,
      height: 280,
      color: const Color(0xffE8F5E3),
      child: const Center(
        child: Icon(Icons.restaurant, size: 80, color: Color(0xff5DAE45)),
      ),
    );
  }

  Widget _ingredientChip(String text, Color backgroundColor) {
    return Container(
      padding: const EdgeInsets.symmetric(horizontal: 14, vertical: 9),
      decoration: BoxDecoration(
        color: backgroundColor,
        borderRadius: BorderRadius.circular(20),
      ),
      child: Text(text, style: const TextStyle(fontWeight: FontWeight.w500)),
    );
  }
}
