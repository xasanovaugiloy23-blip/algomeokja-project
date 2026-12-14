import 'dart:io';

import 'package:flutter/material.dart';
import 'package:image_picker/image_picker.dart';

import '../services/api_service.dart';

class UploadScreen extends StatefulWidget {
  const UploadScreen({super.key});

  @override
  State<UploadScreen> createState() => _UploadScreenState();
}

class _UploadScreenState extends State<UploadScreen> {
  File? _selectedImage;

  bool _isUploading = false;

  List<String> _ingredients = [];

  final ImagePicker _picker = ImagePicker();

  // -------------------------
  // 사진 선택
  // -------------------------
  Future<void> _pickImage() async {
    try {
      final XFile? image = await _picker.pickImage(
        source: ImageSource.gallery,
        imageQuality: 85,
      );

      if (image == null) {
        return;
      }

      setState(() {
        _selectedImage = File(image.path);
        _ingredients = [];
      });
    } catch (e) {
      if (!mounted) return;

      ScaffoldMessenger.of(
        context,
      ).showSnackBar(SnackBar(content: Text('사진을 선택할 수 없습니다: $e')));
    }
  }

  // -------------------------
  // 사진 업로드
  // -------------------------
  Future<void> _uploadImage() async {
    if (_selectedImage == null) {
      ScaffoldMessenger.of(
        context,
      ).showSnackBar(const SnackBar(content: Text('먼저 냉장고 사진을 선택해주세요.')));
      return;
    }

    setState(() {
      _isUploading = true;
    });

    try {
      final ingredients = await ApiService.uploadImage(_selectedImage!);

      if (!mounted) return;

      setState(() {
        _ingredients = ingredients
            .map<String>((item) => item['name'].toString())
            .toList();

        _isUploading = false;
      });

      ScaffoldMessenger.of(
        context,
      ).showSnackBar(const SnackBar(content: Text('재료를 성공적으로 인식했습니다! 🎉')));
    } catch (e) {
      if (!mounted) return;

      setState(() {
        _isUploading = false;
      });

      ScaffoldMessenger.of(
        context,
      ).showSnackBar(SnackBar(content: Text('업로드 실패: $e')));
    }
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: AppBar(
        title: const Text(
          '냉장고 사진 등록',
          style: TextStyle(fontWeight: FontWeight.bold),
        ),
      ),

      body: SingleChildScrollView(
        padding: const EdgeInsets.all(20),

        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,

          children: [
            const Text(
              '냉장고를 찍어보세요 📸',
              style: TextStyle(fontSize: 26, fontWeight: FontWeight.bold),
            ),

            const SizedBox(height: 10),

            const Text(
              '사진을 올리면 AI가 냉장고 속 재료를 찾아드립니다.',
              style: TextStyle(color: Colors.grey, fontSize: 16),
            ),

            const SizedBox(height: 30),

            // -------------------------
            // 사진 영역
            // -------------------------
            GestureDetector(
              onTap: _pickImage,

              child: Container(
                width: double.infinity,
                height: 300,

                decoration: BoxDecoration(
                  color: const Color(0xffF3F7F1),

                  borderRadius: BorderRadius.circular(25),

                  border: Border.all(color: const Color(0xffDDE8D8)),
                ),

                child: _selectedImage == null
                    ? const Column(
                        mainAxisAlignment: MainAxisAlignment.center,

                        children: [
                          Icon(
                            Icons.camera_alt_outlined,
                            size: 70,
                            color: Color(0xff5DAE45),
                          ),

                          SizedBox(height: 15),

                          Text(
                            '사진을 선택해주세요',
                            style: TextStyle(
                              fontSize: 18,
                              fontWeight: FontWeight.bold,
                            ),
                          ),

                          SizedBox(height: 8),

                          Text(
                            '눌러서 갤러리에서 사진 선택',
                            style: TextStyle(color: Colors.grey),
                          ),
                        ],
                      )
                    : ClipRRect(
                        borderRadius: BorderRadius.circular(25),

                        child: Image.file(
                          _selectedImage!,
                          width: double.infinity,
                          height: double.infinity,
                          fit: BoxFit.cover,
                        ),
                      ),
              ),
            ),

            const SizedBox(height: 25),

            // -------------------------
            // 업로드 버튼
            // -------------------------
            SizedBox(
              width: double.infinity,
              height: 55,

              child: ElevatedButton(
                onPressed: _isUploading ? null : _uploadImage,

                style: ElevatedButton.styleFrom(
                  backgroundColor: const Color(0xff5DAE45),

                  foregroundColor: Colors.white,

                  shape: RoundedRectangleBorder(
                    borderRadius: BorderRadius.circular(15),
                  ),
                ),

                child: _isUploading
                    ? const SizedBox(
                        width: 24,
                        height: 24,

                        child: CircularProgressIndicator(
                          color: Colors.white,
                          strokeWidth: 2.5,
                        ),
                      )
                    : const Text(
                        'AI로 재료 찾기',
                        style: TextStyle(
                          fontSize: 17,
                          fontWeight: FontWeight.bold,
                        ),
                      ),
              ),
            ),

            // -------------------------
            // AI 결과
            // -------------------------
            if (_ingredients.isNotEmpty) ...[
              const SizedBox(height: 35),

              const Text(
                'AI가 찾은 재료 🥕',
                style: TextStyle(fontSize: 22, fontWeight: FontWeight.bold),
              ),

              const SizedBox(height: 15),

              Wrap(
                spacing: 10,
                runSpacing: 10,

                children: _ingredients.map((ingredient) {
                  return Container(
                    padding: const EdgeInsets.symmetric(
                      horizontal: 16,
                      vertical: 10,
                    ),

                    decoration: BoxDecoration(
                      color: const Color(0xffE8F5E3),

                      borderRadius: BorderRadius.circular(30),
                    ),

                    child: Text(
                      ingredient,
                      style: const TextStyle(
                        fontSize: 16,
                        fontWeight: FontWeight.w600,
                      ),
                    ),
                  );
                }).toList(),
              ),
            ],
          ],
        ),
      ),
    );
  }
}
