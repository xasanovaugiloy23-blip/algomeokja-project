import 'package:flutter/material.dart';

class AllRecipesScreen extends StatelessWidget {
  const AllRecipesScreen({super.key});

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: AppBar(
        title: const Text(
          '전체 레시피',
          style: TextStyle(fontWeight: FontWeight.bold),
        ),
      ),

      body: ListView(
        padding: const EdgeInsets.all(20),

        children: [
          TextField(
            decoration: InputDecoration(
              hintText: '레시피를 검색해보세요',

              prefixIcon: const Icon(Icons.search),

              filled: true,

              fillColor: Colors.white,

              border: OutlineInputBorder(
                borderRadius: BorderRadius.circular(16),

                borderSide: BorderSide.none,
              ),
            ),
          ),

          const SizedBox(height: 20),

          const Text(
            '카테고리',
            style: TextStyle(fontSize: 20, fontWeight: FontWeight.bold),
          ),

          const SizedBox(height: 12),

          SizedBox(
            height: 42,

            child: ListView(
              scrollDirection: Axis.horizontal,

              children: [
                _category('전체'),
                _category('한식'),
                _category('양식'),
                _category('중식'),
                _category('일식'),
                _category('간식'),
              ],
            ),
          ),

          const SizedBox(height: 25),

          _recipe('크림 파스타', '양식'),

          _recipe('김치볶음밥', '한식'),

          _recipe('닭볶음탕', '한식'),

          _recipe('계란 오믈렛', '양식'),

          _recipe('비빔밥', '한식'),

          _recipe('볶음우동', '일식'),

          _recipe('샌드위치', '간식'),
        ],
      ),
    );
  }

  Widget _category(String text) {
    return Container(
      margin: const EdgeInsets.only(right: 10),

      padding: const EdgeInsets.symmetric(horizontal: 18),

      decoration: BoxDecoration(
        color: const Color(0xffE8F5E3),
        borderRadius: BorderRadius.circular(20),
      ),

      child: Center(
        child: Text(text, style: const TextStyle(color: Color(0xff5DAE45))),
      ),
    );
  }

  Widget _recipe(String title, String category) {
    return Container(
      margin: const EdgeInsets.only(bottom: 15),

      padding: const EdgeInsets.all(18),

      decoration: BoxDecoration(
        color: Colors.white,
        borderRadius: BorderRadius.circular(20),
      ),

      child: Row(
        children: [
          Container(
            width: 75,
            height: 75,

            decoration: BoxDecoration(
              color: const Color(0xffF0F7ED),
              borderRadius: BorderRadius.circular(16),
            ),

            child: const Icon(
              Icons.restaurant,
              size: 35,
              color: Color(0xff5DAE45),
            ),
          ),

          const SizedBox(width: 15),

          Expanded(
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,

              children: [
                Text(
                  title,
                  style: const TextStyle(
                    fontSize: 18,
                    fontWeight: FontWeight.bold,
                  ),
                ),

                const SizedBox(height: 5),

                Text(category, style: const TextStyle(color: Colors.grey)),
              ],
            ),
          ),

          const Icon(Icons.chevron_right),
        ],
      ),
    );
  }
}
