import 'package:flutter/material.dart';

import 'screens/splash_screen.dart';
//import 'screens/login_screen.dart';
//import 'screens/signup_screen.dart';
import 'screens/main_screen.dart';
import 'screens/all_recipes_screen.dart';
import 'screens/home_screen.dart';
//import 'widgets/bottom_nav.dart';

void main() {
  runApp(const AlgoMeokjaApp());
}

class AlgoMeokjaApp extends StatelessWidget {
  const AlgoMeokjaApp({super.key});

  @override
  Widget build(BuildContext context) {
    return MaterialApp(
      debugShowCheckedModeBanner: false,

      title: '알고먹자',

      theme: ThemeData(
        useMaterial3: true,
        scaffoldBackgroundColor: const Color(0xffF8FAF7),
        colorScheme: ColorScheme.fromSeed(seedColor: const Color(0xff5DAE45)),
        appBarTheme: const AppBarTheme(
          backgroundColor: Colors.transparent,
          elevation: 0,
        ),
      ),

      initialRoute: '/',

      routes: {
        '/': (context) => const SplashScreen(),

        '/login': (context) => const HomeScreen(),

        '/signup': (context) => const HomeScreen(),

        '/home': (context) => const MainScreen(),

        '/all-recipes': (context) => const AllRecipesScreen(),
      },
    );
  }
}
