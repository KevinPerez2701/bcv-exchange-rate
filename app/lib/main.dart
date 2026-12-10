import 'package:flutter/material.dart';
import 'package:http/http.dart' as http;
import 'package:flutter/services.dart';

void main() {
  runApp(const MyApp());
}

class MyApp extends StatelessWidget {
  const MyApp({super.key});

  @override
  Widget build(BuildContext context) {
    return MaterialApp(
      title: 'BCV',
      theme: ThemeData(
        colorScheme: ColorScheme.fromSeed(seedColor: Colors.green, brightness: Brightness.dark),
        brightness: Brightness.dark,
      ),
      home: const MyHomePage(title: 'Dólar/Euro BCV'),
    );
  }
}

enum Currency { usd, eur, usdt, todoticket }

class MyHomePage extends StatefulWidget {
  const MyHomePage({super.key, required this.title});
  final String title;
  @override
  State<MyHomePage> createState() => _MyHomePageState();
}

class _MyHomePageState extends State<MyHomePage> {
  double? usdRate;
  double? eurRate;
  double? usdtRate;
  Currency selected = Currency.usd;
  bool loading = false;
  String? error;

  final TextEditingController usdController = TextEditingController(text: '1.00');
  final TextEditingController bsController = TextEditingController();

  @override
  void initState() {
    super.initState();
    _fetchRate();
  }

  Future<void> _fetchRate() async {
    setState(() { loading = true; error = null; });
    try {
      final uri = Uri.parse('https://actualizar-bcv-1065826013549.us-central1.run.app/');
      final res = await http.get(uri).timeout(const Duration(seconds: 10));
      if (res.statusCode == 200) {
        final parsed = _parseRates(res.body.trim());
        if (parsed[Currency.usd] != null || parsed[Currency.eur] != null || parsed[Currency.usdt] != null) {
          setState(() {
            usdRate = parsed[Currency.usd];
            eurRate = parsed[Currency.eur];
            usdtRate = parsed[Currency.usdt];
          });
          _recalculateFromBase();
        } else {
          setState(() { error = 'No se pudieron obtener tasas.'; });
        }
      } else {
        setState(() { error = 'Error HTTP ${res.statusCode}'; });
      }
    } catch (e) {
      setState(() { error = 'Error: $e'; });
    } finally {
      setState(() { loading = false; });
    }
  }

  Map<Currency, double?> _parseRates(String body) {
    double? parseAfter(String pattern) {
      final re = RegExp('(?:$pattern)[\\s:=-]*([0-9]+[.,][0-9]+|[0-9]+)', caseSensitive: false);
      final m = re.firstMatch(body);
      if (m != null) {
        final raw = m.group(1)!.replaceAll(',', '.');
        return double.tryParse(raw);
      }
      return null;
    }

    double? usd = parseAfter('usd|d[óo]lar|\$');
    double? eur = parseAfter('eur|euro|€');
    double? usdt = parseAfter('usdt|tether');

    if (usd == null || eur == null || usdt == null) {
      final nums = RegExp(r'([0-9]+[.,][0-9]+|[0-9]+)')
          .allMatches(body)
          .map((m) => double.tryParse(body.substring(m.start, m.end).replaceAll(',', '.')))
          .whereType<double>()
          .toList();
      if (nums.length >= 3) {
        usd ??= nums[0];
        eur ??= nums[1];
        usdt ??= nums[2];
      } else if (nums.length == 2) {
        usd ??= nums[0];
        eur ??= nums[1];
      } else if (nums.length == 1) {
        usd ??= nums[0];
      }
    }

    return { Currency.usd: usd, Currency.eur: eur, Currency.usdt: usdt };
  }

  void _recalculateFromBase() {
    if (selected == Currency.todoticket) {
      final base = double.tryParse(usdController.text.replaceAll(',', '.')) ?? 0;
      final bs = (base - 0.01) / 1.006;
      bsController.text = _formatBs(bs);
    } else {
      final rate = _currentRate();
      if (rate == null) return;
      final base = double.tryParse(usdController.text.replaceAll(',', '.')) ?? 0;
      final bs = base * rate;
      bsController.text = _formatBs(bs);
    }
  }

  void _recalculateFromBs() {
    if (selected == Currency.todoticket) {
      final bs = double.tryParse(bsController.text.replaceAll(',', '.')) ?? 0;
      final base = (bs * 1.006) + 0.01;
      usdController.text = base.toStringAsFixed(2);
    } else {
      final rate = _currentRate();
      if (rate == null) return;
      final bs = double.tryParse(bsController.text.replaceAll(',', '.')) ?? 0;
      final base = rate == 0 ? 0 : bs / rate;
      usdController.text = base.toStringAsFixed(2);
    }
  }

  void _resetValues() {
    setState(() {
      usdController.text = '1.00';
      error = null;
    });
    _recalculateFromBase();
  }

  double? _currentRate() {
    return selected == Currency.usd ? usdRate : selected == Currency.eur ? eurRate : usdtRate;
  }

  String _formatBs(double value) {
    final s = value.toStringAsFixed(2);
    return s.replaceAll('.', ',');
  }

  @override
  Widget build(BuildContext context) {
    final symbol = selected == Currency.usd ? '\$' : selected == Currency.eur ? '€' : selected == Currency.usdt ? '\$' : 'Bs';
    return Scaffold(
      appBar: AppBar(
        title: Text(widget.title),
        actions: [
          IconButton(
            icon: const Icon(Icons.restart_alt),
            tooltip: 'Restablecer',
            onPressed: _resetValues,
          ),
          IconButton(
            icon: const Icon(Icons.refresh),
            tooltip: 'Actualizar',
            onPressed: loading ? null : _fetchRate,
          )
        ],
      ),
      body: Padding(
        padding: const EdgeInsets.all(16.0),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Wrap(spacing: 8, children: [
              ChoiceChip(
                label: const Text('Dólar'),
                selected: selected == Currency.usd,
                onSelected: (v) {
                  if (v) setState(() => selected = Currency.usd);
                  _recalculateFromBase();
                },
              ),
              ChoiceChip(
                label: const Text('Euro'),
                selected: selected == Currency.eur,
                onSelected: (v) {
                  if (v) setState(() => selected = Currency.eur);
                  _recalculateFromBase();
                },
              ),
              ChoiceChip(
                label: const Text('USDT'),
                selected: selected == Currency.usdt,
                onSelected: (v) {
                  if (v) setState(() => selected = Currency.usdt);
                  _recalculateFromBase();
                },
              ),
              ChoiceChip(
                label: const Text('TodoTicket'),
                selected: selected == Currency.todoticket,
                onSelected: (v) {
                  if (v) setState(() => selected = Currency.todoticket);
                  _recalculateFromBase();
                },
              ),
            ]),
            const SizedBox(height: 16),
            if (loading) const LinearProgressIndicator(),
            if (error != null) ...[
              Text(error!, style: const TextStyle(color: Colors.red)),
              const SizedBox(height: 8),
            ],
            if (selected != Currency.todoticket && _currentRate() != null)
              Row(
                children: [
                  Text('Tasa: ${_formatBs(_currentRate()!)} Bs por $symbol'),
                  IconButton(
                    icon: const Icon(Icons.copy_outlined),
                    tooltip: 'Copiar tasa',
                    onPressed: () {
                      Clipboard.setData(ClipboardData(text: _formatBs(_currentRate()!)));
                      ScaffoldMessenger.of(context).showSnackBar(
                        SnackBar(content: Text('Copiado: ${_formatBs(_currentRate()!)}')),
                      );
                    },
                  )
                ],
              ),
            const SizedBox(height: 16),
            _AmountRow(
              label: symbol,
              prefix: '',
              child: _LabeledField(
                label: symbol,
                prefix: '',
                controller: usdController,
                hint: '1.00',
                onChanged: (_) => _recalculateFromBase(),
                copyValue: () => usdController.text,
              ),
            ),
            _AmountRow(
              label: 'Bs',
              prefix: 'Bs',
              child: _LabeledField(
                label: 'Bs',
                prefix: 'Bs',
                controller: bsController,
                hint: '0,00',
                onChanged: (_) => _recalculateFromBs(),
                copyValue: () => bsController.text,
              ),
            ),
            const Spacer(),
            
          ],
        ),
      ),
    );
  }
}

class _LabeledField extends StatelessWidget {
  final String label;
  final String prefix;
  final TextEditingController controller;
  final String hint;
  final void Function(String) onChanged;
  final String Function() copyValue;
  const _LabeledField({
    required this.label,
    required this.prefix,
    required this.controller,
    required this.hint,
    required this.onChanged,
    required this.copyValue,
  });

  @override
  Widget build(BuildContext context) {
    return Row(
      children: [
        Expanded(
          child: TextField(
            controller: controller,
            keyboardType: const TextInputType.numberWithOptions(decimal: true),
            decoration: InputDecoration(
              prefixText: label,
              hintText: hint,
              border: const UnderlineInputBorder(),
            ),
            onChanged: onChanged,
          ),
        ),
        IconButton(
          icon: const Icon(Icons.copy_outlined),
          onPressed: () {
            final v = copyValue();
            Clipboard.setData(ClipboardData(text: v));
            ScaffoldMessenger.of(context).showSnackBar(
              SnackBar(content: Text('Copiado: $v')),
            );
          },
        ),
      ],
    );
  }
}

class _AmountRow extends StatelessWidget {
  final String label;
  final String prefix;
  final Widget child;
  const _AmountRow({required this.label, required this.prefix, required this.child});

  @override
  Widget build(BuildContext context) {
    return Padding(
      padding: const EdgeInsets.symmetric(vertical: 8.0),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Text(label, style: const TextStyle(fontSize: 18, fontWeight: FontWeight.bold)),
          const SizedBox(height: 6),
          child,
        ],
      ),
    );
  }
}
