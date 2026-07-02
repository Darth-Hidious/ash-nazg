//! GLiNER relation-extraction smoke test (pure Rust): NER + RE composed pipeline.
use composable::*;
use orp::model::Model;
use orp::pipeline::*;
use orp::params::RuntimeParameters;
use gliner::util::result::Result;
use gliner::model::params::Parameters;
use gliner::model::pipeline::{token::TokenPipeline, relation::RelationPipeline};
use gliner::model::input::{text::TextInput, relation::schema::RelationSchema};
use gliner::model::output::relation::RelationOutput;

fn main() -> Result<()> {
    const MODEL: &str = "models/gliner-multitask-large-v0.5/onnx/model.onnx";
    const TOK: &str   = "models/gliner-multitask-large-v0.5/tokenizer.json";
    let params = Parameters::default();
    let runtime = RuntimeParameters::default();

    let mut schema = RelationSchema::new();
    for r in ["supplies", "disrupts", "affects", "located in", "owns", "partners with"] { schema.push(r); }

    let input = TextInput::from_str(
        &["TSMC supplies advanced chips to Apple and Nvidia. A cyberattack disrupted ASML's EUV shipments, which affects TSMC's Arizona fab."],
        &["company", "product", "facility", "event", "location"],
    )?;

    println!("loading model…");
    let model = Model::new(MODEL, runtime)?;
    let pipeline = composed![
        TokenPipeline::new(TOK)?.to_composable(&model, &params),
        RelationPipeline::default(TOK, &schema)?.to_composable(&model, &params)
    ];
    let output: RelationOutput = pipeline.apply(input)?;
    println!("=== relations (subject --rel--> object | conf) ===");
    for seq in &output.relations {
        for r in seq {
            println!("{} --{}--> {}  ({:.2})", r.subject(), r.class(), r.object(), r.probability());
        }
    }
    Ok(())
}
