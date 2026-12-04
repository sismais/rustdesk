// SisHelpDesk — tela do cliente (exe "só recebe conexão").
// Copiado para flutter/lib/sismais/ pelo sismais/personalizar.py. Mockup aprovado em
// sismais/mockups/tela-principal.html (aba Cliente).
import 'dart:async';
import 'dart:convert';

import 'package:flutter/material.dart';
import 'package:flutter/services.dart';
import 'package:flutter_hbb/common.dart';
import 'package:flutter_hbb/models/platform_model.dart';
import 'package:flutter_hbb/models/state_model.dart';
import 'package:get/get.dart';
import 'package:window_manager/window_manager.dart';

class SismaisCores {
  static const navy = Color(0xFF10293F);
  static const ciano = Color(0xFF45E5E5);
  static const amarelo = Color(0xFFFFB800);
  static const fundo = Color(0xFFF8FAFC);
  static const cartao = Colors.white;
  static const texto = Color(0xFF333333);
  static const textoSec = Color(0xFF666666);
  static const borda = Color(0xFFE5E5E5);
  static const sucesso = Color(0xFF157F3C);
}

const kSismaisClienteTamanho = Size(380, 530);

class SismaisClienteHome extends StatefulWidget {
  const SismaisClienteHome({super.key});

  @override
  State<SismaisClienteHome> createState() => _SismaisClienteHomeState();
}

class _SismaisClienteHomeState extends State<SismaisClienteHome> {
  Timer? _timerStatus;

  @override
  void initState() {
    super.initState();
    // A janela do modo "só recebe" é dimensionada pelo conteúdo; aqui o tamanho é fixo.
    imcomingOnlyHomeSize = kSismaisClienteTamanho;
    WidgetsBinding.instance.addPostFrameCallback((_) {
      windowManager.setSize(getIncomingOnlyHomeSize());
    });
    // No upstream, quem atualiza o estado é o painel da tela principal, que esta tela
    // substitui; sem isto o aviso fica preso em "Sem conexão".
    _timerStatus =
        periodic_immediate(const Duration(seconds: 1), _atualizarStatus);
  }

  @override
  void dispose() {
    _timerStatus?.cancel();
    super.dispose();
  }

  Future<void> _atualizarStatus() async {
    final status =
        jsonDecode(await bind.mainGetConnectStatus()) as Map<String, dynamic>;
    switch (status['status_num']) {
      case 0:
        stateGlobal.svcStatus.value = SvcStatus.connecting;
        break;
      case 1:
        stateGlobal.svcStatus.value = SvcStatus.ready;
        break;
      default:
        stateGlobal.svcStatus.value = SvcStatus.notReady;
    }
  }

  @override
  Widget build(BuildContext context) {
    final model = gFFI.serverModel;
    return Material(
      color: SismaisCores.fundo,
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.stretch,
        children: [
          Container(
            color: SismaisCores.navy,
            padding: const EdgeInsets.fromLTRB(22, 16, 22, 18),
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Image.asset('assets/sismais_logo_op1.png',
                    height: 36,
                    fit: BoxFit.contain,
                    alignment: Alignment.centerLeft,
                    errorBuilder: (_, __, ___) => const SizedBox(height: 36)),
                const SizedBox(height: 4),
                const Text('Suporte remoto',
                    style: TextStyle(color: Color(0xD9FFFFFF), fontSize: 13)),
              ],
            ),
          ),
          Padding(
            padding: const EdgeInsets.fromLTRB(22, 18, 22, 0),
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                const Text('Passe estes dados ao técnico da Sismais',
                    style: TextStyle(
                        color: SismaisCores.navy,
                        fontSize: 18,
                        fontWeight: FontWeight.w600,
                        height: 1.3)),
                const SizedBox(height: 14),
                _Dado(rotulo: 'ID de acesso', controller: model.serverId),
                const SizedBox(height: 12),
                _Dado(
                    rotulo: 'Senha',
                    controller: model.serverPasswd,
                    espacamento: 2.5),
                const SizedBox(height: 6),
                const Text('A senha vale enquanto esta janela estiver aberta.',
                    style: TextStyle(fontSize: 12, color: SismaisCores.textoSec)),
                const SizedBox(height: 12),
                _BotaoCopiar(
                    id: model.serverId, senha: model.serverPasswd),
                const SizedBox(height: 12),
                Obx(() => _Status(stateGlobal.svcStatus.value)),
              ],
            ),
          ),
          const Spacer(),
          Container(
            decoration: const BoxDecoration(
                border: Border(top: BorderSide(color: SismaisCores.borda))),
            padding: const EdgeInsets.fromLTRB(22, 4, 12, 4),
            child: Row(
              children: [
                const Expanded(
                  child: Text('Terminou? É só fechar esta janela.',
                      style:
                          TextStyle(fontSize: 12, color: SismaisCores.textoSec)),
                ),
                TextButton(
                  onPressed: () => _mostrarSobre(context),
                  child: const Text('Sobre',
                      style: TextStyle(
                          fontSize: 12,
                          color: SismaisCores.textoSec,
                          decoration: TextDecoration.underline)),
                ),
              ],
            ),
          ),
        ],
      ),
    );
  }
}

class _Dado extends StatelessWidget {
  final String rotulo;
  final TextEditingController controller;
  final double espacamento;

  const _Dado(
      {required this.rotulo, required this.controller, this.espacamento = 0.5});

  @override
  Widget build(BuildContext context) {
    return ClipRRect(
      borderRadius: BorderRadius.circular(10),
      child: Container(
        decoration: BoxDecoration(
          color: SismaisCores.cartao,
          border: Border.all(color: SismaisCores.borda),
          borderRadius: BorderRadius.circular(10),
        ),
        child: IntrinsicHeight(
          child: Row(
            crossAxisAlignment: CrossAxisAlignment.stretch,
            children: [
              Container(width: 4, color: SismaisCores.ciano),
              Expanded(
                child: Padding(
                  padding: const EdgeInsets.fromLTRB(12, 10, 10, 10),
                  child: ValueListenableBuilder<TextEditingValue>(
                    valueListenable: controller,
                    builder: (context, valor, _) => Row(
                      children: [
                        Expanded(
                          child: Column(
                            crossAxisAlignment: CrossAxisAlignment.start,
                            children: [
                              Text(rotulo,
                                  style: const TextStyle(
                                      fontSize: 12,
                                      color: SismaisCores.textoSec,
                                      fontWeight: FontWeight.w500)),
                              SelectableText(
                                valor.text.isEmpty ? '…' : valor.text,
                                maxLines: 1,
                                style: TextStyle(
                                    fontSize: 26,
                                    fontWeight: FontWeight.w600,
                                    color: SismaisCores.navy,
                                    letterSpacing: espacamento,
                                    fontFeatures: const [
                                      FontFeature.tabularFigures()
                                    ]),
                              ),
                            ],
                          ),
                        ),
                      ],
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
}

class _BotaoCopiar extends StatefulWidget {
  final TextEditingController id;
  final TextEditingController senha;
  const _BotaoCopiar({required this.id, required this.senha});

  @override
  State<_BotaoCopiar> createState() => _BotaoCopiarState();
}

class _BotaoCopiarState extends State<_BotaoCopiar> {
  bool _copiado = false;
  Timer? _volta;

  @override
  void dispose() {
    _volta?.cancel();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    return AnimatedBuilder(
      animation: Listenable.merge([widget.id, widget.senha]),
      builder: (context, _) {
        final id = widget.id.text.replaceAll(' ', '');
        final senha = widget.senha.text;
        final pronto = id.isNotEmpty && senha.isNotEmpty;
        return SizedBox(
          width: double.infinity,
          height: 44,
          child: OutlinedButton(
            style: OutlinedButton.styleFrom(
              foregroundColor: SismaisCores.navy,
              side: const BorderSide(color: SismaisCores.borda),
              backgroundColor: SismaisCores.cartao,
              shape: RoundedRectangleBorder(
                  borderRadius: BorderRadius.circular(8)),
            ),
            onPressed: !pronto
                ? null
                : () {
                    Clipboard.setData(
                        ClipboardData(text: 'ID: $id\nSenha: $senha'));
                    setState(() => _copiado = true);
                    _volta?.cancel();
                    _volta = Timer(const Duration(seconds: 2), () {
                      if (mounted) setState(() => _copiado = false);
                    });
                  },
            child: Text(_copiado ? 'Copiado!' : 'Copiar ID e senha',
                style: const TextStyle(fontWeight: FontWeight.w600)),
          ),
        );
      },
    );
  }
}

class _Status extends StatelessWidget {
  final SvcStatus status;
  const _Status(this.status);

  @override
  Widget build(BuildContext context) {
    late final Color fundo, cor, ponto;
    late final String texto;
    switch (status) {
      case SvcStatus.ready:
        fundo = const Color(0xFFE8F5EC);
        cor = SismaisCores.sucesso;
        ponto = SismaisCores.sucesso;
        texto = 'Pronto. Aguardando o técnico.';
        break;
      case SvcStatus.connecting:
        fundo = const Color(0xFFEEF2F6);
        cor = SismaisCores.navy;
        ponto = SismaisCores.navy;
        texto = 'Conectando ao servidor da Sismais…';
        break;
      case SvcStatus.notReady:
        fundo = const Color(0xFFFFF6DF);
        cor = const Color(0xFF7A5600);
        ponto = SismaisCores.amarelo;
        texto = 'Sem conexão. Confira a internet; tentamos de novo sozinhos.';
        break;
    }
    return Container(
      width: double.infinity,
      padding: const EdgeInsets.symmetric(horizontal: 14, vertical: 12),
      decoration:
          BoxDecoration(color: fundo, borderRadius: BorderRadius.circular(10)),
      child: Row(
        children: [
          Container(
              width: 10,
              height: 10,
              decoration: BoxDecoration(color: ponto, shape: BoxShape.circle)),
          const SizedBox(width: 10),
          Expanded(
              child: Text(texto,
                  style: TextStyle(
                      color: cor, fontSize: 14, fontWeight: FontWeight.w500))),
        ],
      ),
    );
  }
}

void _mostrarSobre(BuildContext context) {
  showDialog(
    context: context,
    builder: (ctx) => AlertDialog(
      title: const Text('SisHelpDesk'),
      content: const SelectableText(
        'Suporte remoto da Sismais Tecnologia.\n\n'
        'Baseado no RustDesk (github.com/rustdesk/rustdesk), '
        '© Purslane Tech Pte. Ltd., licença AGPL-3.0.\n'
        'Código desta versão: github.com/sismais/rustdesk',
        style: TextStyle(fontSize: 13, height: 1.5),
      ),
      actions: [
        TextButton(
            onPressed: () => Navigator.of(ctx).pop(),
            child: const Text('Fechar')),
      ],
    ),
  );
}
