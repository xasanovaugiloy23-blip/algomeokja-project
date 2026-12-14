import 'package:flutter/material.dart';
import 'upload_screen.dart';

class HomeScreen extends StatelessWidget {
  const HomeScreen({super.key});

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      backgroundColor: const Color(0xffF7F5F0),

      body: SafeArea(
        child: SingleChildScrollView(
          physics: const BouncingScrollPhysics(),
          padding: const EdgeInsets.only(bottom: 35),

          child: Column(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              // =====================================================
              // HEADER
              // =====================================================
              Padding(
                padding: const EdgeInsets.fromLTRB(22, 20, 22, 0),

                child: Row(
                  mainAxisAlignment: MainAxisAlignment.spaceBetween,

                  children: [
                    Column(
                      crossAxisAlignment: CrossAxisAlignment.start,

                      children: [
                        Row(
                          children: [
                            // 알고먹자 로고
                            Container(
                              width: 46,
                              height: 46,
                              decoration: BoxDecoration(
                                color: const Color(0xff202820),
                                borderRadius: BorderRadius.circular(15),
                                boxShadow: [
                                  BoxShadow(
                                    color: const Color(
                                      0xff202820,
                                    ).withValues(alpha: 0.18),
                                    blurRadius: 12,
                                    offset: const Offset(0, 5),
                                  ),
                                ],
                              ),
                              child: Stack(
                                alignment: Alignment.center,
                                children: [
                                  // 냉장고
                                  Container(
                                    width: 22,
                                    height: 28,
                                    decoration: BoxDecoration(
                                      color: const Color(0xffE8F2E2),
                                      borderRadius: BorderRadius.circular(6),
                                    ),
                                  ),

                                  // 냉장고 손잡이
                                  Positioned(
                                    right: 9,
                                    top: 10,
                                    child: Container(
                                      width: 2.5,
                                      height: 8,
                                      decoration: BoxDecoration(
                                        color: const Color(0xff202820),
                                        borderRadius: BorderRadius.circular(2),
                                      ),
                                    ),
                                  ),

                                  // 잎사귀
                                  Positioned(
                                    right: 7,
                                    top: 7,
                                    child: Transform.rotate(
                                      angle: -0.5,
                                      child: const Icon(
                                        Icons.eco_rounded,
                                        size: 15,
                                        color: Color(0xff7FC36A),
                                      ),
                                    ),
                                  ),
                                ],
                              ),
                            ),

                            const SizedBox(width: 11),

                            // 브랜드 이름
                            Column(
                              crossAxisAlignment: CrossAxisAlignment.start,
                              children: [
                                const Text(
                                  '알고먹자',
                                  style: TextStyle(
                                    fontSize: 22,
                                    fontWeight: FontWeight.w900,
                                    color: Color(0xff202820),
                                    letterSpacing: -0.8,
                                  ),
                                ),

                                const SizedBox(height: 1),

                                Text(
                                  'SMART FOOD · AI',
                                  style: TextStyle(
                                    fontSize: 8,
                                    fontWeight: FontWeight.w700,
                                    letterSpacing: 1.2,
                                    color: Colors.grey.shade500,
                                  ),
                                ),
                              ],
                            ),
                          ],
                        ),

                        const SizedBox(height: 5),

                        Text(
                          '오늘도 냉장고를 맛있게 비워볼까요?',
                          style: TextStyle(
                            fontSize: 12,
                            color: Colors.grey.shade600,
                          ),
                        ),
                      ],
                    ),

                    Container(
                      width: 43,
                      height: 43,

                      decoration: BoxDecoration(
                        color: Colors.white,
                        borderRadius: BorderRadius.circular(15),

                        boxShadow: [
                          BoxShadow(
                            color: Colors.black.withValues(alpha: 0.06),
                            blurRadius: 15,
                            offset: const Offset(0, 5),
                          ),
                        ],
                      ),

                      child: const Icon(
                        Icons.notifications_none_rounded,
                        color: Color(0xff303930),
                      ),
                    ),
                  ],
                ),
              ),

              const SizedBox(height: 27),

              // =====================================================
              // HERO - AI CHEF
              // =====================================================
              Padding(
                padding: const EdgeInsets.symmetric(horizontal: 18),

                child: Container(
                  width: double.infinity,
                  padding: const EdgeInsets.fromLTRB(23, 22, 18, 18),

                  decoration: BoxDecoration(
                    color: const Color(0xffDDE9D7),

                    borderRadius: BorderRadius.circular(30),

                    boxShadow: [
                      BoxShadow(
                        color: const Color(0xff788D70).withValues(alpha: 0.15),

                        blurRadius: 22,
                        offset: const Offset(0, 9),
                      ),
                    ],
                  ),

                  child: Column(
                    crossAxisAlignment: CrossAxisAlignment.start,

                    children: [
                      Row(
                        crossAxisAlignment: CrossAxisAlignment.start,

                        children: [
                          Expanded(
                            child: Column(
                              crossAxisAlignment: CrossAxisAlignment.start,

                              children: [
                                Container(
                                  padding: const EdgeInsets.symmetric(
                                    horizontal: 10,
                                    vertical: 6,
                                  ),

                                  decoration: BoxDecoration(
                                    color: Colors.white.withValues(alpha: 0.75),

                                    borderRadius: BorderRadius.circular(20),
                                  ),

                                  child: const Row(
                                    mainAxisSize: MainAxisSize.min,

                                    children: [
                                      Icon(
                                        Icons.auto_awesome_rounded,
                                        size: 13,
                                        color: Color(0xff5A7453),
                                      ),

                                      SizedBox(width: 5),

                                      Text(
                                        'AI CHEF',
                                        style: TextStyle(
                                          fontSize: 10,
                                          fontWeight: FontWeight.w900,
                                          color: Color(0xff5A7453),
                                        ),
                                      ),
                                    ],
                                  ),
                                ),

                                const SizedBox(height: 15),

                                const Text(
                                  '냉장고를 열었는데\n뭘 먹을지 모르겠다면?',
                                  style: TextStyle(
                                    fontSize: 24,
                                    height: 1.25,
                                    fontWeight: FontWeight.w900,
                                    color: Color(0xff1D291E),
                                    letterSpacing: -0.7,
                                  ),
                                ),

                                const SizedBox(height: 9),

                                Text(
                                  '재료를 보여주세요.\n오늘 먹을 메뉴를 찾아드릴게요.',
                                  style: TextStyle(
                                    fontSize: 12,
                                    height: 1.5,
                                    color: Colors.grey.shade700,
                                  ),
                                ),
                              ],
                            ),
                          ),

                          const SizedBox(width: 5),

                          // 음식 일러스트 영역
                          Container(
                            width: 82,
                            height: 150,

                            decoration: BoxDecoration(
                              color: Colors.white.withValues(alpha: 0.5),
                              borderRadius: BorderRadius.circular(40),
                            ),

                            child: const Center(
                              child: Text('🍳', style: TextStyle(fontSize: 57)),
                            ),
                          ),
                        ],
                      ),

                      const SizedBox(height: 18),

                      // 사진 분석 버튼
                      SizedBox(
                        width: double.infinity,
                        height: 54,

                        child: ElevatedButton(
                          onPressed: () {
                            Navigator.push(
                              context,
                              MaterialPageRoute(
                                builder: (context) => const UploadScreen(),
                              ),
                            );
                          },

                          style: ElevatedButton.styleFrom(
                            backgroundColor: const Color(0xff202B20),
                            foregroundColor: Colors.white,
                            elevation: 0,

                            shape: RoundedRectangleBorder(
                              borderRadius: BorderRadius.circular(17),
                            ),
                          ),

                          child: const Row(
                            mainAxisAlignment: MainAxisAlignment.center,

                            children: [
                              Icon(Icons.camera_alt_rounded, size: 20),

                              SizedBox(width: 9),

                              Text(
                                '냉장고 사진으로 시작하기',
                                style: TextStyle(
                                  fontSize: 14,
                                  fontWeight: FontWeight.w800,
                                ),
                              ),

                              SizedBox(width: 8),

                              Icon(Icons.arrow_forward_rounded, size: 17),
                            ],
                          ),
                        ),
                      ),
                    ],
                  ),
                ),
              ),

              const SizedBox(height: 28),

              // =====================================================
              // 냉장고 STATUS
              // =====================================================
              Padding(
                padding: const EdgeInsets.symmetric(horizontal: 22),

                child: Row(
                  mainAxisAlignment: MainAxisAlignment.spaceBetween,

                  children: [
                    const Text(
                      '내 냉장고',
                      style: TextStyle(
                        fontSize: 19,
                        fontWeight: FontWeight.w900,
                        color: Color(0xff202820),
                      ),
                    ),

                    Text(
                      '자세히 보기  ›',
                      style: TextStyle(
                        fontSize: 11,
                        color: Colors.grey.shade600,
                        fontWeight: FontWeight.w600,
                      ),
                    ),
                  ],
                ),
              ),

              const SizedBox(height: 13),

              SizedBox(
                height: 118,

                child: ListView(
                  padding: const EdgeInsets.symmetric(horizontal: 18),
                  scrollDirection: Axis.horizontal,

                  children: [
                    fridgeStatus(
                      emoji: '🥬',
                      title: '냉장고',
                      value: '12',
                      subtitle: '가지 재료',
                      background: const Color(0xffE5EEDC),
                    ),

                    fridgeStatus(
                      emoji: '⏰',
                      title: '주의',
                      value: '3',
                      subtitle: '곧 만료돼요',
                      background: const Color(0xffF8E8D3),
                    ),

                    fridgeStatus(
                      emoji: '🍽️',
                      title: '추천',
                      value: '5',
                      subtitle: '만들 수 있어요',
                      background: const Color(0xffE8E4EF),
                    ),
                  ],
                ),
              ),

              const SizedBox(height: 30),

              // =====================================================
              // 오늘 뭐 먹지?
              // =====================================================
              Padding(
                padding: const EdgeInsets.symmetric(horizontal: 22),

                child: Row(
                  mainAxisAlignment: MainAxisAlignment.spaceBetween,

                  children: [
                    const Column(
                      crossAxisAlignment: CrossAxisAlignment.start,

                      children: [
                        Text(
                          '오늘 뭐 먹지?',
                          style: TextStyle(
                            fontSize: 20,
                            fontWeight: FontWeight.w900,
                            color: Color(0xff202820),
                          ),
                        ),

                        SizedBox(height: 4),

                        Text(
                          '지금 있는 재료로 만들 수 있어요',
                          style: TextStyle(
                            fontSize: 11,
                            color: Color(0xff7B817B),
                          ),
                        ),
                      ],
                    ),

                    Container(
                      padding: const EdgeInsets.symmetric(
                        horizontal: 10,
                        vertical: 6,
                      ),

                      decoration: BoxDecoration(
                        color: const Color(0xffE6EFDF),
                        borderRadius: BorderRadius.circular(12),
                      ),

                      child: const Text(
                        'AI PICK',
                        style: TextStyle(
                          fontSize: 9,
                          fontWeight: FontWeight.w900,
                          color: Color(0xff5C7854),
                        ),
                      ),
                    ),
                  ],
                ),
              ),

              const SizedBox(height: 15),

              // =====================================================
              // 음식 카드 가로 스크롤
              // =====================================================
              SizedBox(
                height: 220,

                child: ListView(
                  padding: const EdgeInsets.symmetric(horizontal: 18),
                  scrollDirection: Axis.horizontal,

                  children: [
                    foodCard(
                      emoji: '🍝',
                      title: '크림 파스타',
                      description: '우유와 치즈로 만드는\n부드러운 한 끼',
                      time: '15분',
                      tag: '재료 충분',
                    ),

                    foodCard(
                      emoji: '🍳',
                      title: '계란 볶음밥',
                      description: '간단하지만 든든한\n오늘의 집밥',
                      time: '10분',
                      tag: '초간단',
                    ),

                    foodCard(
                      emoji: '🥗',
                      title: '신선한 샐러드',
                      description: '냉장고 채소를 활용한\n가벼운 한 끼',
                      time: '8분',
                      tag: '건강식',
                    ),
                  ],
                ),
              ),

              const SizedBox(height: 28),

              // =====================================================
              // AI TIP
              // =====================================================
              Padding(
                padding: const EdgeInsets.symmetric(horizontal: 20),

                child: Container(
                  width: double.infinity,
                  padding: const EdgeInsets.all(18),

                  decoration: BoxDecoration(
                    color: const Color(0xff202820),
                    borderRadius: BorderRadius.circular(23),
                  ),

                  child: Row(
                    children: [
                      Container(
                        width: 45,
                        height: 45,

                        decoration: BoxDecoration(
                          color: Colors.white.withValues(alpha: 0.12),
                          borderRadius: BorderRadius.circular(14),
                        ),

                        child: const Center(
                          child: Text('💡', style: TextStyle(fontSize: 23)),
                        ),
                      ),

                      const SizedBox(width: 13),

                      Expanded(
                        child: Column(
                          crossAxisAlignment: CrossAxisAlignment.start,

                          children: [
                            const Text(
                              '알고먹자 TIP',
                              style: TextStyle(
                                color: Color(0xffC9E3BD),
                                fontSize: 11,
                                fontWeight: FontWeight.w800,
                              ),
                            ),

                            const SizedBox(height: 4),

                            const Text(
                              '유통기한이 가까운 재료부터\n사용하면 음식물 쓰레기를 줄일 수 있어요.',
                              style: TextStyle(
                                color: Colors.white,
                                fontSize: 12,
                                height: 1.45,
                              ),
                            ),
                          ],
                        ),
                      ),
                    ],
                  ),
                ),
              ),
            ],
          ),
        ),
      ),
    );
  }

  // =============================================================
  // 냉장고 상태 카드
  // =============================================================

  Widget fridgeStatus({
    required String emoji,
    required String title,
    required String value,
    required String subtitle,
    required Color background,
  }) {
    return Container(
      width: 145,
      margin: const EdgeInsets.only(right: 11),

      padding: const EdgeInsets.all(15),

      decoration: BoxDecoration(
        color: background,
        borderRadius: BorderRadius.circular(22),
      ),

      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,

        children: [
          Row(
            mainAxisAlignment: MainAxisAlignment.spaceBetween,

            children: [
              Text(emoji, style: const TextStyle(fontSize: 23)),

              Text(
                title,
                style: TextStyle(
                  fontSize: 10,
                  color: Colors.grey.shade700,
                  fontWeight: FontWeight.w700,
                ),
              ),
            ],
          ),

          const Spacer(),

          Row(
            crossAxisAlignment: CrossAxisAlignment.end,

            children: [
              Text(
                value,
                style: const TextStyle(
                  fontSize: 23,
                  fontWeight: FontWeight.w900,
                  color: Color(0xff202820),
                ),
              ),

              const SizedBox(width: 5),

              Padding(
                padding: const EdgeInsets.only(bottom: 3),

                child: Text(
                  subtitle,
                  style: TextStyle(fontSize: 10, color: Colors.grey.shade700),
                ),
              ),
            ],
          ),
        ],
      ),
    );
  }

  // =============================================================
  // 음식 카드
  // =============================================================

  Widget foodCard({
    required String emoji,
    required String title,
    required String description,
    required String time,
    required String tag,
  }) {
    return Container(
      width: 250,

      margin: const EdgeInsets.only(right: 13),

      padding: const EdgeInsets.all(16),

      decoration: BoxDecoration(
        color: Colors.white,
        borderRadius: BorderRadius.circular(25),

        boxShadow: [
          BoxShadow(
            color: Colors.black.withValues(alpha: 0.055),
            blurRadius: 16,
            offset: const Offset(0, 7),
          ),
        ],
      ),

      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,

        children: [
          Row(
            children: [
              Container(
                width: 70,
                height: 70,

                decoration: BoxDecoration(
                  color: const Color(0xffF4F1E9),
                  borderRadius: BorderRadius.circular(20),
                ),

                child: Center(
                  child: Text(emoji, style: const TextStyle(fontSize: 39)),
                ),
              ),

              const SizedBox(width: 13),

              Expanded(
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,

                  children: [
                    Container(
                      padding: const EdgeInsets.symmetric(
                        horizontal: 8,
                        vertical: 4,
                      ),

                      decoration: BoxDecoration(
                        color: const Color(0xffEDF4E8),
                        borderRadius: BorderRadius.circular(9),
                      ),

                      child: Text(
                        tag,
                        style: const TextStyle(
                          fontSize: 9,
                          fontWeight: FontWeight.w800,
                          color: Color(0xff5D7955),
                        ),
                      ),
                    ),

                    const SizedBox(height: 7),

                    Text(
                      title,
                      maxLines: 1,
                      overflow: TextOverflow.ellipsis,

                      style: const TextStyle(
                        fontSize: 16,
                        fontWeight: FontWeight.w900,
                        color: Color(0xff202820),
                      ),
                    ),
                  ],
                ),
              ),
            ],
          ),

          const SizedBox(height: 13),

          Text(
            description,
            style: TextStyle(
              fontSize: 11,
              height: 1.45,
              color: Colors.grey.shade600,
            ),
          ),

          const Spacer(),

          Row(
            children: [
              Icon(
                Icons.schedule_rounded,
                size: 14,
                color: Colors.grey.shade500,
              ),

              const SizedBox(width: 4),

              Text(
                time,
                style: TextStyle(fontSize: 10, color: Colors.grey.shade600),
              ),

              const Spacer(),

              const Icon(
                Icons.arrow_forward_rounded,
                size: 17,
                color: Color(0xff5D7955),
              ),
            ],
          ),
        ],
      ),
    );
  }
}
